_SHARD = 0
_NSHARD = 1
PROBE_CORE2_SRC = '"""P_pubchem probe core (lever 3). Embedded verbatim into the Kaggle notebook (written to /kaggle/working and imported,\nso worker processes can import it) and imported directly by the local smoke test.\n\nPer molecule:\n  1. f.z logits of the A+B FPNet ensemble, exactly like Engine.model_logits: z = 0.5 * (mean per-spectrum logits +\n     mean per-polarity merged-spectrum logits); models averaged inside ModelBank.\n  2. PubChem window: +-10 ppm around the target neutral mass (median over the molecule\'s spectra), no subsampling.\n  3. pass 1 (src/casmi/pubchem.py tier): partial f.z on the ECFP4 block of the selected bits, keep top PC_N1 = 1000.\n  4. pass 2: full selected-bit fingerprints, full f.z, sort descending.\n  5. walk down the f.z order, compute the metric score key (tautomer-canonical InChIKey14); keep a structure only if\n     its key is NOT in the candidate pool (train U COCONUT) and not already listed; stop at 25.\n  An empty list becomes the single \'CCO\' fallback (never padded).\nReading: sum of reciprocal ranks of PubChem-only truths / ~130 public molecules.\n"""\nfrom __future__ import annotations\n\nimport os\nimport time\n\nimport numpy as np\n\nPC_N1 = int(os.environ.get(\'CASMI_PC_N1\', 5000))   # ours: overridable from CFG[\'PC_N1\']\nPPM = 10.0\nK = int(os.environ.get(\'CASMI_PC_K\', 25))   # ours: list depth, raised for PC_JOIN_N\n\n_W = {}\n\n\n# ------------------------------------------------------------------------------------------ model part (main process)\ndef molecule_logits(bank, spectra):\n    """spectra: list of dict(mz, it, mode, adduct, prec, ce, ce_n). Returns z_avg (nbits,) float32 or None."""\n    from casmi import chem, fpnet\n    from casmi.spectra import merge_spectra\n    items_s = []\n    for s in spectra:\n        pm, pi = fpnet.prep_peaks(s[\'mz\'], s[\'it\'], s[\'prec\'])\n        ce_ok = s[\'ce\'] is not None and not np.isnan(s[\'ce\'])\n        items_s.append(dict(mz=pm, it=pi, prec=float(s[\'prec\']), adduct_ix=chem.adduct_index(s[\'adduct\']),\n                            ce=float(s[\'ce\']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,\n                            n_merged=min(int(s.get(\'ce_n\', 1)), 8), mode=float(s[\'mode\'])))\n    items_m = []\n    for md in (1, -1):\n        grp = [s for s in spectra if s[\'mode\'] == md]\n        if not grp:\n            continue\n        mm, ii = merge_spectra([(s[\'mz\'], s[\'it\']) for s in grp])\n        prec = float(np.median([s[\'prec\'] for s in grp]))\n        pm, pi = fpnet.prep_peaks(mm, ii, prec)\n        ces = [s[\'ce\'] for s in grp if s[\'ce\'] is not None and not np.isnan(s[\'ce\'])]\n        adducts = [s[\'adduct\'] for s in grp]\n        ad = max(adducts, key=adducts.count)          # deterministic tie-break (first occurrence)\n        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),\n                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,\n                            n_merged=min(sum(max(1, int(s.get(\'ce_n\', 1))) for s in grp), 8), mode=float(md)))\n    if not items_s:\n        return None\n    zs, _ = bank.logits_el(items_s)\n    zm, _ = bank.logits_el(items_m)\n    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)\n\n\n# ------------------------------------------------------------------------------------------ PubChem part (workers)\ndef init_worker(pc_dir, bits_path, pool_meta_path, code_dir=None):\n    import sys\n    if code_dir and code_dir not in sys.path:\n        sys.path.insert(0, code_dir)\n    import pandas as pd\n    from casmi import chem\n    _W[\'chem\'] = chem\n    _W[\'mass\'] = np.load(os.path.join(pc_dir, \'pc_mass.npy\'), mmap_mode=\'r\')\n    _W[\'off\'] = np.load(os.path.join(pc_dir, \'pc_off.npy\'), mmap_mode=\'r\')\n    _W[\'buf\'] = np.load(os.path.join(pc_dir, \'pc_smiles.npy\'), mmap_mode=\'r\')\n    bits = np.load(bits_path)\n    _W[\'bits\'] = bits\n    _W[\'sel_e\'] = np.where(bits < 4096)[0]\n    _W[\'raw_e\'] = bits[_W[\'sel_e\']]\n    _W[\'pool_keys\'] = set(pd.read_parquet(pool_meta_path, columns=[\'key\']).key.values.tolist())\n    _drop = os.environ.get(\'CASMI_DROP_KEYS\')      # ours (EXP002 dbdrop validation): these keys count as NOT in the\n    if _drop and os.path.exists(_drop):            # pool, so the PubChem channel may return them; unset = unchanged\n        _W[\'pool_keys\'] -= set(open(_drop).read().split())\n    r = chem._rdkit()\n    _W[\'ecfp4\'] = r[\'gen\'].GetMorganGenerator(radius=2, fpSize=4096)\n    _W[\'Chem\'] = r[\'Chem\']\n\n\ndef _window(target):\n    tol = target * PPM * 1e-6\n    a = int(np.searchsorted(_W[\'mass\'], target - tol, \'left\')); b = int(np.searchsorted(_W[\'mass\'], target + tol, \'right\'))\n    off = np.asarray(_W[\'off\'][a:b + 1]).astype(np.int64)\n    if b <= a:\n        return []\n    raw = bytes(_W[\'buf\'][off[0]:off[-1]])\n    base = off[0]\n    return [raw[off[i] - base:off[i + 1] - base].decode(\'ascii\') for i in range(b - a)]\n\n\ndef probe_one(task):\n    """task = (molecule_id, target_mass, z (nbits,) float32). Returns (molecule_id, [smiles], [f.z], [score keys], diag dict)."""\n    mid, target, z = task\n    t0 = time.time()\n    chem = _W[\'chem\']; Chem = _W[\'Chem\']; gen = _W[\'ecfp4\']\n    smis = _window(float(target))\n    n = len(smis)\n    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0)\n    if n == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    raw_e = _W[\'raw_e\']; z_e = z[_W[\'sel_e\']].astype(np.float32)\n    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)\n    for i, s in enumerate(smis):\n        m = Chem.MolFromSmiles(s)\n        if m is None:\n            continue\n        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True\n    sc1 = E @ z_e\n    sc1[~ok] = -np.inf\n    n1 = min(PC_N1, int(ok.sum()))\n    diag[\'n_pass1\'] = n1\n    if n1 == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]\n    bits = _W[\'bits\']\n    fz, idx = [], []\n    for i in top1:\n        fp = chem.raw_fingerprint(smis[i])\n        if fp is None:\n            continue\n        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))\n    diag[\'n_pass2\'] = len(idx)\n    order = np.argsort(-np.asarray(fz), kind=\'stable\')\n    out, out_fz, out_k, seen = [], [], [], set()\n    for o in order:\n        s = smis[idx[o]]\n        k = chem.score_key(s)\n        diag[\'n_keyed\'] += 1\n        if k is None or k in seen:\n            continue\n        seen.add(k)\n        if k in _W[\'pool_keys\']:\n            diag[\'n_in_pool\'] += 1\n            continue\n        out.append(s); out_fz.append(float(fz[o])); out_k.append(k)\n        if len(out) >= K:\n            break\n    diag[\'n_listed\'] = len(out)\n    diag[\'secs\'] = time.time() - t0\n    return mid, out, out_fz, out_k, diag\n\n# ==== ours: PubChem-channel popularity prior, from wangpenghua\'s public notebook casmi26-v29-fusion-pop-glmh\n# (Apache-2.0, \'v17 patch\'), renamed so the original probe stays the default; active only when\n# CASMI_POP_DIR is set and CASMI_POP_LAM > 0 (CFG[\'PC_POP_LAM\']). ====\n\n# ---- v17 patch: popularity prior (log1p SID + log1p PMID from PubChem, mapped onto this store by stereo-stripped SMILES) ----\n_POP_DIR = os.environ.get(\'CASMI_POP_DIR\'); _POP_LAM = float(os.environ.get(\'CASMI_POP_LAM\', \'0\')); _POP_UNION = int(os.environ.get(\'CASMI_POP_UNION\', \'0\'))\n_init_worker0 = init_worker\n_probe_one0 = probe_one\n\n\ndef init_worker_pop(pc_dir, bits_path, pool_meta_path, code_dir=None):\n    _init_worker0(pc_dir, bits_path, pool_meta_path, code_dir)\n    if _POP_DIR:\n        ls = np.load(os.path.join(_POP_DIR, \'pc_lsid.npy\'), mmap_mode=\'r\')\n        lp = np.load(os.path.join(_POP_DIR, \'pc_lpmid.npy\'), mmap_mode=\'r\')\n        if len(ls) == len(_W[\'mass\']) == len(lp):      # ours: arrays must be row-aligned with the PubChem tier\n            _W[\'ls\'], _W[\'lp\'] = ls, lp\n        else:\n            print(\'popularity arrays not aligned with the PubChem tier -> prior off\', len(ls), len(_W[\'mass\']), flush=True)\n\n\ndef probe_one_pop(task):\n    mid, target, z = task\n    t0 = time.time()\n    chem = _W[\'chem\']; Chem = _W[\'Chem\']; gen = _W[\'ecfp4\']\n    tol = float(target) * PPM * 1e-6\n    a0 = int(np.searchsorted(_W[\'mass\'], float(target) - tol, \'left\'))\n    smis = _window(float(target))\n    n = len(smis)\n    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0, fz_top=None)\n    if n == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    raw_e = _W[\'raw_e\']; z_e = z[_W[\'sel_e\']].astype(np.float32)\n    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)\n    for i, s in enumerate(smis):\n        m = Chem.MolFromSmiles(s)\n        if m is None:\n            continue\n        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True\n    sc1 = E @ z_e\n    sc1[~ok] = -np.inf\n    n1 = min(PC_N1, int(ok.sum()))\n    diag[\'n_pass1\'] = n1\n    if n1 == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]\n    use_pop = (\'ls\' in _W) and _POP_LAM > 0\n    pop = (np.asarray(_W[\'ls\'][a0:a0 + n], np.float32) + np.asarray(_W[\'lp\'][a0:a0 + n], np.float32)) if use_pop else np.zeros(n, np.float32)\n    if use_pop and _POP_UNION > 0:\n        pp = np.where(ok, pop, -np.inf); ku = min(_POP_UNION, int(ok.sum()))\n        top1 = np.union1d(top1, np.argpartition(-pp, ku - 1)[:ku])\n    bits = _W[\'bits\']\n    fz, idx = [], []\n    for i in top1:\n        fp = chem.raw_fingerprint(smis[i])\n        if fp is None:\n            continue\n        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))\n    diag[\'n_pass2\'] = len(idx)\n    if not idx:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    fz = np.asarray(fz, np.float64); idx = np.asarray(idx)\n    keyc = {}\n    def key(j):\n        if j not in keyc:\n            keyc[j] = chem.score_key(smis[idx[j]]); diag[\'n_keyed\'] += 1\n        return keyc[j]\n    for j in np.argsort(-fz, kind=\'stable\'):        # gate quantity = v16\'s pc_fz[0] (best non-pool structure by raw f.z)\n        k = key(j)\n        if k is not None and k not in _W[\'pool_keys\']:\n            diag[\'fz_top\'] = float(fz[j]); break\n    zf = (fz - fz.mean()) / (fz.std() + 1e-9)\n    sc = zf + _POP_LAM * pop[idx]\n    order = np.argsort(-sc, kind=\'stable\')\n    out, out_s, out_k, seen = [], [], [], set()\n    for j in order:\n        k = key(j)\n        if k is None or k in seen:\n            continue\n        seen.add(k)\n        if k in _W[\'pool_keys\']:\n            diag[\'n_in_pool\'] += 1\n            continue\n        out.append(smis[idx[j]]); out_s.append(float(sc[j])); out_k.append(k)\n        if len(out) >= K:\n            break\n    diag[\'n_listed\'] = len(out)\n    diag[\'secs\'] = time.time() - t0\n    return mid, out, out_s, out_k, diag\n\nif _POP_DIR and _POP_LAM > 0:                 # ours: switch the channel over to the popularity variants\n    init_worker, probe_one = init_worker_pop, probe_one_pop\n'
EXCLUDE_IK14 = ['ACRGNQCNIGRVMA', 'ADQWZZPCGOXVIC', 'AERWTVOXUHXGAE', 'AEYUKLGVHVHAGC', 'AKFIXMYXISUTAF', 'AMHOAZHBZTUXEP', 'AOSOHBROROWIHR', 'APODVSVTRILENH', 'AQFSCHZBYWUHCK', 'AQOXEJNYXXLRQQ', 'AYPLIOBOODCTDR', 'BCXXBFMWUYYHIF', 'BDWXGEIHUXSMQS', 'BJELTSYBAHKXRW', 'BJNLLBUOHPVGFT', 'BOCUVDNZFZFUED', 'BRTLKRNVNFIOPJ', 'BVIXPBFQDINHQZ', 'BZUOLYMOFNKIJQ', 'CABVTRNMFUVUDM', 'CDLVFVFTRQPQFU', 'CDXFCVVUIBFQQB', 'CEMXHAPUFJOOSV', 'CFAJIMXUZRPYDP', 'CFKMVGJGLGKFKI', 'CILLXFBAACIQNS', 'CJPQIRJHIZUAQP', 'CKSJXOVLXUMMFF', 'CLKIYIWKKBDFBS', 'COCYGNDCWFKTMF', 'COZGVWWQELXCSX', 'CULOSTKKOWNTPX', 'CXOLVKMMHKZPPM', 'CZGUSIXMZVURDU', 'DHAXSUMTBBBFBJ', 'DHYLZDVDOQLEAQ', 'DQDAYGNAKTZFIW', 'DRNCLLOPWVCWGB', 'DTDSAWVUFPGDMX', 'DTZRNHXICQIDQQ', 'DWHWGYILIWWFAI', 'DXYUAIFZCFRPTH', 'DYARIVMCYYQNNQ', 'DYCBCGZSPKZVRY', 'DZFZXPPHBWCXPQ', 'FBOZXECLQNJBKD', 'FBPINGSGHKXIQA', 'FDGQSTZJBFJUBT', 'FDULCEKAOVWBTQ', 'FLKPEMZONWLCSK', 'FPGSEBKFEJEOSA', 'FQGNKSXLEDAGFC', 'FQUDJJZUNNQPPW', 'FQWLMRXWKZGLFI', 'FUTHBNRZCFKVQZ', 'FVJZICDDDAWZPV', 'GFBKORZTTCHDGY', 'GLVVKKSPKXTQRB', 'GNISQJGXJIDKDJ', 'GNUBOQVVIAMPSG', 'GQIJYUMTOUBHSH', 'GUWANAIOLGNGNK', 'GXAHXPDRXNWFIX', 'HGXFBVDWWKPUKZ', 'HJJPJSXJAXAIPN', 'HLVVITIHAZBPKB', 'HNJZOHHIXSIJFG', 'HOTNRZRMYIRTPN', 'HPHUVLMMVZITSG', 'HPYDSVWYXXKHRD', 'HWIGZMADSFQMOI', 'HXHKKYNHNQVAAX', 'IBRKLUSXDYATLG', 'IDMNDTVGFAYTCQ', 'IDUNGWJLADYQNW', 'IEXUUTBAKJZBHY', 'IFJOEEYQNQPPHO', 'IGYLPKLXFDOQGM', 'IKBDZTUBAQMHJD', 'IKROECYDDLFKEA', 'ILFXTFOFBZONOR', 'IPWKGIFRRBGCJO', 'IPXPVEJAQOLVSV', 'IQWXFMQSQNSHKI', 'IRQXZTBHNKVIRL', 'ITAJSGQMWYFBGD', 'IVOODSRSVJPWLY', 'JDCUZDZHEYRJMU', 'JEKNPVYFNMZRJG', 'JFDDFGLNZWNJTK', 'JFOZKMSJYSPYLN', 'JICVQXRGWUXWMP', 'JJGJURLQFWNLSP', 'JLICHNCFTLFZJN', 'JTVPZMFULRWINT', 'JXWAQRJFONLTSI', 'KAJMZANRKFVVKV', 'KDCGOANMDULRCW', 'KKASQLHJLDPKHK', 'KQJGPGHQDDZVHJ', 'KQTSQSVDAUIWJH', 'KSMVZQYAVGTKIV', 'KTUXFHGUHYRDNF', 'KUASSSAVQTUJGE', 'KVUHRGCWHSLKBK', 'KYGZCKSPAKDVKC', 'LBCSKUSUYQVKDB', 'LCHMSLHVXVQJDG', 'LCTYGGXMQYUYHL', 'LDZJXIQSQMRKGI', 'LJNNQVFOVQWDMN', 'LJWPEDHNPDOGIV', 'LKFKLNVRGGOAKP', 'LKSFITIHGZYUMQ', 'LLLXKOHOTQDYHM', 'LNCSQEMUTCXCFO', 'LVLZQWAKRNUKIL', 'LWJWHWGMUBQMKG', 'LZXXRASHAINSDN', 'MFOKOKHNSVUKON', 'MIJYXULNPSFWEK', 'MMXRVDKVOINEFC', 'MPEKURMZTPLRQE', 'MPJBVZKNLCGQHF', 'MQDRUGPJOPOTJB', 'MQEPWBMWFIVRPS', 'MZRUKYPBLUTZDF', 'NAEZQNRJBHPTCW', 'NAMBJCHNETWBCH', 'NFNVDJGXRFEYTK', 'NGGYSPUAKQMTNP', 'NLEBIOOXCVAHBD', 'NNPPLRJHBQPBAQ', 'NPNDUIMQBJIGQS', 'NPUXQAACUNUHIX', 'NQAIVVRCFAMKLM', 'NRFICHYLZGZDAG', 'NRLYXUSZNSYAJC', 'OCUJLLGVOUDECM', 'ODXHCQRPIURWTJ', 'OJPLCPBWIQWABI', 'OKUGUNDXBGUFPA', 'ONEVFKLUHNNRNQ', 'OQIOHYHRGZNZCW', 'OTCCIMWXFLJLIA', 'OWWJIYCJJLVSON', 'OYSKVILZFAAMME', 'OZKTVDIYALBSMA', 'OZMHKRBQDGOIDU', 'PCNVPYXJHIVHBW', 'PLFFUZALKUXPFW', 'QBKPRNCJBCIRJE', 'QCGYEFHYQACXPY', 'QKDHVEHKHGYWMD', 'QLZMOQILAYMPIF', 'QMBUCWVILCOIEG', 'QSAJFYGMYZDTSH', 'QUKGYYKBILRGFE', 'QWLHSFULTXXQLE', 'QYYCNBNXSCGWDD', 'QZMAEYDIHWEEAF', 'RAHBGWKEPAQNFF', 'RDCGCASRUKHMQH', 'RFWUSNKOJMKNAK', 'RJZFGBNKPOVCHQ', 'RKHXDCVAPIMDMG', 'RLDKFJHHHPZZSZ', 'RLTDMRMWVUCOAI', 'RNDZBENGSPMLSC', 'RNXZPKOEJUFJON', 'RPWYCEBUPDNVLU', 'RRZXIRBKKLTSOM', 'RXDMAYSSBPYBFW', 'RXWXPKXKJZHTEJ', 'RYBHZNMPMHOBAR', 'SBXFNAPGWOTRJF', 'SFHGIKBNUCLDBR', 'SGEUEXJZQFSBNX', 'SJOXOZFIJKNJKJ', 'SLFGIOIONGJGRT', 'SQVRJYDIVLDZDD', 'SVJMLYUFVDMUHP', 'TUGFYHINOTVYSA', 'TXJZRSRTYPUYRW', 'UHBYWPGGCSDKFX', 'UJCGYTCAMOHYCG', 'UJLXYODCHAELLY', 'UKAUYVFTDYCKQA', 'UQOQENZZLBSFKO', 'UVZZDDLIOJPDKX', 'UWBDLNOCIDGPQE', 'UWFFHFCGOLUSSJ', 'UWKQSNNFCGGAFS', 'UWSMKYBKUPAEJQ', 'VITQCDLNBVTCJS', 'VMBPWANOQIHTJG', 'VNERDJKKLMBZTG', 'VNOYUJKHFWYWIR', 'VNQRSFQBEKLVHZ', 'VOUDTVRGPAGHGA', 'VPDGQGZVNVFJGD', 'VUNSQJRBLNQFPQ', 'VVGAQVZLAQTOFF', 'WCDWBPCFGJXFJZ', 'WGZDBVOTUVNQFP', 'WIDIORLKUZCAMX', 'WKEDVNSFRWHDNR', 'WKXVAXOSIPTXEC', 'WLYFADQAJKNNQG', 'WNZQDUSMALZDQF', 'WOXWUZCRWJWTRT', 'WSGPLSDARZNMCW', 'WUHNUKMYHIABFE', 'WVMUCBHSEHBMKA', 'WWIDEZOUVSJVHS', 'WWZKQHOCKIZLMA', 'WXEMUKVRWINVJS', 'XAUGWFWQVYXATQ', 'XCEIXRWKIFQZDC', 'XJIPREFALCDWRQ', 'XKQKXKRCMAJADR', 'XLKQWAMTMYIQMG', 'XMLSXPIVAXONDL', 'XMVQWNRDPAAMJB', 'XNPGJLFSSITLAB', 'XPYGWWVHYLRURU', 'XQPQKPDEDMGAPV', 'XWOLWJSHOPYCNG', 'XXUXXCZCUGIGPP', 'YAVQULWQXQRTKS', 'YFRCIZKNEWNNHS', 'YFSJBBMDQKSVOR', 'YGOKCUTVSFRDFI', 'YIWJEBPTHXRHQF', 'YQIWCUKZIPUVPY', 'YSGVSTJGBYXXIM', 'YYCQDSISASSAEO', 'YYZUSRORWSJGET', 'ZGJXYRPLBATJNC', 'ZHYQCBCBTQWPLC', 'ZOJAINJCZSVZGW', 'ZSVLMDBFFSSVAK', 'ZXONBNBMIDUHPG', 'ZYCPOFCEARIARF']
_POPULATION = 'hold'
_WORKERS = 0
_FLUSH = 216
_BUDGET_H = 8.3
_MAX_MOLS = 432
"""S1 data (EXP002): simulated pool-absent (dbdrop) PubChem candidate groups for a learned PubChem-tier ranker.

Kaggle CPU script kernel, internet off. One shard per kernel (SHARD / NSHARD below), so shards run in parallel without
using GPU quota.

Query molecules: structures withheld by the fold-safe split (fold 'hold', never seen by fpnet_fold0.pt) that are in a
natural-product catalogue (pool_np > 0, same rule as the validation notebooks' fold0_np_keys), minus the fold0_np
validation molecules (aux dataset list), so S1 can be scored on the val_fold0np_dbdrop dump without leakage.

Per molecule, mirroring the PubChem-only channel (vendor/fork_src/pc/pc_runner.py + probe_core2.py) with the truth
treated as absent from the pool:
  z      fold-safe FPNet logits (probe_core2.molecule_logits, CPU)
  window +-10 ppm PubChem tier around the median neutral mass; ECFP4 partial f.z over all rows; shortlist = top PC_N1
         by partial score U top POP_UNION by popularity; full f.z on the shortlist
  keep   per metric key the best f.z row; drop keys that are in the pool (except the truth: dbdrop); keep the top K_FZ
         by f.z U top K_POP by popularity U (nothing else: the truth is only present if it got there on its own)
  group  best_pool_fz over the pool window without the truth key; n_window; n_short; truth_in_window / truth rank
Output: /kaggle/working/pc_groups_<shard>.parquet (one row per kept candidate) and pc_groups_<shard>_meta.parquet
(one row per molecule). Candidate SMILES are written so features can be added later; nothing is printed.
"""

import faulthandler
import glob
import json
import os
os.environ.setdefault('OMP_NUM_THREADS', '1')   # fork-safe: no OpenMP pool in the parent before the worker fork
os.environ.setdefault('MKL_NUM_THREADS', '1')
import sys
import time
import zlib
faulthandler.dump_traceback_later(1800, repeat=True)   # if anything stalls, print every thread's stack each 30 min

import numpy as np

SHARD = int(os.environ.get('SHARD', globals().get('_SHARD', 0)))
NSHARD = int(os.environ.get('NSHARD', globals().get('_NSHARD', 2)))
POPULATION = globals().get('_POPULATION', 'np')   # 'np': hold structures in an NP catalogue; 'hold': every hold structure
CFG = dict(SEED=0, MAX_SPEC=6, PC_N1=5000, POP_UNION=200, K_FZ=150, K_POP=50,
           WORKERS=int(globals().get('_WORKERS', 4)) or max(4, (os.cpu_count() or 8) - 8), MAX_MOLS=int(globals().get('_MAX_MOLS', 0)),
           FLUSH=int(globals().get('_FLUSH', 0)),          # >0: write part files every FLUSH molecules (big runs)
           BUDGET_S=float(globals().get('_BUDGET_H', 11.0)) * 3600, ADDUCTS=['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+',
                                         '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-'])
WORK = '/kaggle/working'
T0 = time.time()
_W = {}
_P = {}   # parent state inherited by forked workers (fold-safe FPNet bank, pool fingerprints)


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


def find(pattern):
    hits = sorted(glob.glob(os.path.join('/kaggle/input', '**', pattern), recursive=True), key=len)
    if not hits:
        raise FileNotFoundError(pattern)
    return hits[0]


# ----------------------------------------------------------------------------------------------- workers ----------
def init(pc_dir, bits_path, pool_meta_path, code_dir, pop_dir, drop_path):
    os.environ['CASMI_DROP_KEYS'] = drop_path
    sys.path.insert(0, code_dir)
    sys.path.insert(0, os.path.join(WORK, 'ours_pc'))
    import probe_core2 as pc
    pc.init_worker(pc_dir, bits_path, pool_meta_path, code_dir)   # applies CASMI_DROP_KEYS to pool_keys
    _W.update(pc._W)
    _W['pc'] = pc
    for k in ('lsid', 'lpmid', 'lpatent', 'np', 'ik14', 'cid'):
        _W[k] = np.load(os.path.join(pop_dir, f'pc_{k}.npy'), mmap_mode='r')


def probe(task):
    mid, target, z, truth_ik, truth_key = task
    chem, Chem, gen = _W['chem'], _W['Chem'], _W['ecfp4']
    tol = float(target) * 10.0 * 1e-6
    a0 = int(np.searchsorted(_W['mass'], float(target) - tol, 'left'))
    smis = _W['pc']._window(float(target))
    n = len(smis)
    g = dict(mid=mid, n_window=n, n_short=0, truth_in_window=False, truth_in_short=False, truth_fz_rank=-1)
    if n == 0:
        return g, []
    iks = np.asarray(_W['ik14'][a0:a0 + n]).astype('U14')
    g['truth_in_window'] = bool((iks == truth_ik).any())
    raw_e = _W['raw_e']; z_e = z[_W['sel_e']].astype(np.float32)
    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)
    for i, s in enumerate(smis):
        m = Chem.MolFromSmiles(s)
        if m is None:
            continue
        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True
    part = E @ z_e
    part[~ok] = -np.inf
    n1 = min(CFG['PC_N1'], int(ok.sum()))
    if n1 == 0:
        return g, []
    short = np.argpartition(-part, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]
    pop = (np.asarray(_W['lsid'][a0:a0 + n], np.float32) + np.asarray(_W['lpmid'][a0:a0 + n], np.float32))
    pp = np.where(ok, pop, -np.inf); ku = min(CFG['POP_UNION'], int(ok.sum()))
    short = np.union1d(short, np.argpartition(-pp, ku - 1)[:ku])
    bits = _W['bits']
    fz, idx = [], []
    for i in short:
        fp = chem.raw_fingerprint(smis[i])
        if fp is None:
            continue
        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))
    g['n_short'] = len(idx)
    if not idx:
        return g, []
    fz = np.asarray(fz); idx = np.asarray(idx)
    g['fz_mean'], g['fz_std'] = float(fz.mean()), float(fz.std())   # production z(f.z) uses the whole shortlist
    order = np.argsort(-fz, kind='stable')
    tr = np.where(iks[idx] == truth_ik)[0]
    if len(tr):
        g['truth_in_short'] = True
        g['truth_fz_rank'] = int(np.where(order == tr[0])[0][0])
    # best row per metric key, drop pool keys (truth removed from pool_keys by CASMI_DROP_KEYS)
    best = {}
    for j in order:
        k = chem.score_key(smis[idx[j]])
        if k is None or k in best or k in _W['pool_keys']:
            continue
        best[k] = j
    keys = list(best)
    js = np.asarray([best[k] for k in keys], np.int64)
    if not len(js):
        return g, []
    f = fz[js]
    popj = pop[idx[js]]
    keep = set(np.argsort(-f, kind='stable')[:CFG['K_FZ']].tolist()) | set(np.argsort(-popj, kind='stable')[:CFG['K_POP']].tolist())
    rows = []
    fzr = (-f).argsort(kind='stable').argsort()
    for q in sorted(keep):
        j = js[q]; r = a0 + idx[j]
        rows.append(dict(mid=mid, key=keys[q], smiles=smis[idx[j]], ik14=iks[idx[j]],
                         is_truth=bool(keys[q] == truth_key or iks[idx[j]] == truth_ik),
                         fz=float(f[q]), fz_rank=int(fzr[q]), part=float(part[idx[j]]),
                         lsid=float(_W['lsid'][r]), lpmid=float(_W['lpmid'][r]), lpatent=float(_W['lpatent'][r]),
                         npbits=int(_W['np'][r]), has_cid=bool(_W['cid'][r] > 0)))
    return g, rows


def prep(t):
    """(mid, ik, key, target, spectra) -> (probe task, group meta) or None. Runs in the worker in FLUSH mode."""
    mid, ik, key, target, spectra = t
    try:
        z = _P['pcore'].molecule_logits(_P['bank'], spectra)
    except Exception as e:
        log('logits error', repr(e)[:120]); z = None
    if z is None:
        return None
    pmass, pkeys = _P['pmass'], _P['pkeys']
    tol = target * 10e-6
    a = np.searchsorted(pmass, target - tol, 'left'); b = np.searchsorted(pmass, target + tol, 'right')
    if b <= a:
        tol = target * 30e-6
        a = np.searchsorted(pmass, target - tol, 'left'); b = np.searchsorted(pmass, target + tol, 'right')
    keep = pkeys[a:b] != key
    best = float('nan')
    if b > a and keep.any():
        F = np.unpackbits(np.asarray(_P['pfp'][a:b]), axis=1)[:, :_P['nbits']].astype(np.float64)[keep]
        best = float((F @ z.astype(np.float64)).max())
    return (mid, target, z, ik, key), dict(best_pool_fz=best)


def full(t):
    r = prep(t)
    if r is None:
        return None
    task, gm = r
    g, rows = probe(task)
    g.update(gm)
    return g, rows


# -------------------------------------------------------------------------------------------------- main ----------
def main():
    import pandas as pd
    import pyarrow as pa
    import pyarrow.compute as pc_
    import pyarrow.parquet as pq
    v3code = os.path.dirname(os.path.dirname(find('casmi26-v3-models/**/casmi/chem.py')))
    sys.path.insert(0, v3code)
    pc_code = os.path.join(WORK, 'ours_pc')                  # vendor probe_core2 source is inlined by the builder
    os.makedirs(pc_code, exist_ok=True)
    with open(os.path.join(pc_code, 'probe_core2.py'), 'w') as fh:
        fh.write(PROBE_CORE2_SRC)
    sys.path.insert(0, pc_code)
    import torch
    torch.set_num_threads(1)
    import rdkit                                          # fail fast: Pool workers that cannot import it are
    log('rdkit', rdkit.__version__)                       # respawned forever and the run never ends (smoke1-3)
    import probe_core2 as pcore
    from casmi import chem, fpnet
    pool_dir = os.path.dirname(find('casmi26-v2-pool/**/pool_meta.parquet'))
    pc_dir = os.path.dirname(find('casmi26-pubchem-tier/**/pc_mass.npy'))
    pop_dir = os.path.dirname(find('casmi26-pubchem-popularity-prior/**/pc_lsid.npy'))
    comp = os.path.dirname(find('train.parquet'))
    ckpt = find('casmi26-fold-safe-fpnet/**/fpnet_fold0.pt')
    split = pd.read_parquet(find('casmi26-fold-safe-fpnet/**/split.parquet'))
    excl = set(EXCLUDE_IK14)                                 # fold0_np validation molecules, inlined by the builder
    pm = pd.read_parquet(os.path.join(pool_dir, 'pool_meta.parquet'), columns=['key', 'mass'])
    pool_np = np.load(os.path.join(pop_dir, 'pool_np.npy'))
    nat = set(pm.key.values[pool_np > 0])
    h = split[(split.fold == 'hold') & (split.key.isin(nat) | (POPULATION == 'hold')) & ~split.inchikey14.isin(excl)]
    shard = pd.Series([zlib.crc32(str(k).encode()) % NSHARD == SHARD for k in h.inchikey14], index=h.index)
    h = h.loc[shard]
    ik2key = dict(zip(h.inchikey14, h.key))
    log('shard', SHARD, '/', NSHARD, 'population', POPULATION, 'structures', len(h), '| excluded val', len(excl),
        '| workers', CFG['WORKERS'])
    # spectra of those structures (test adducts, base peak >= 1000), <= MAX_SPEC per structure
    want = pa.array(sorted(ik2key))
    pf = pq.ParquetFile(os.path.join(comp, 'train.parquet'))
    cols = ['inchikey14', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities', 'collision_energy_ev',
            'ionization_mode', 'base_peak_intensity', 'ingest_lib']
    parts = []
    for rg in range(pf.num_row_groups):
        t = pf.read_row_group(rg, columns=cols)
        m = pc_.and_(pc_.is_in(t['inchikey14'], value_set=want),
                     pc_.is_in(t['adduct'], value_set=pa.array(CFG['ADDUCTS'])))
        t = t.filter(m)
        if t.num_rows:
            parts.append(t.to_pandas())
    q = pd.concat(parts, ignore_index=True)
    q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]
    q = q.sample(frac=1.0, random_state=CFG['SEED']).sort_values('inchikey14', kind='stable')
    q = q.groupby('inchikey14', group_keys=False).head(CFG['MAX_SPEC']).reset_index(drop=True)
    mols = list(q.groupby('inchikey14', sort=True))
    if CFG['MAX_MOLS']:
        mols = mols[:CFG['MAX_MOLS']]
    log('molecules with spectra', len(mols), 'spectra', len(q))
    drop_path = os.path.join(WORK, f'drop_keys_{SHARD}.txt')
    with open(drop_path, 'w') as fh:
        fh.write('\n'.join(sorted(set(ik2key[k] for k, _ in mols))) + '\n')
    bank = fpnet.ModelBank([ckpt], device='cpu')
    bits = np.load(os.path.join(pool_dir, 'fp_bits.npy')); nbits = len(bits)
    pmass = pm.mass.values.astype(np.float64)
    pkeys = pm.key.to_numpy(dtype=object)
    pfp = np.load(os.path.join(pool_dir, 'pool_fp.npy'), mmap_mode='r')
    if CFG['FLUSH']:
        return run_parallel(mols, chem, pcore, bank, pmass, pkeys, pfp, nbits, nat_keys=nat, ik2key=ik2key,
                            initargs=(pc_dir, os.path.join(pool_dir, 'fp_bits.npy'),
                                      os.path.join(pool_dir, 'pool_meta.parquet'), v3code, pop_dir, drop_path))
    tasks, gmeta = [], {}
    for ik, sub in mols:
        nm = chem.neutral_mass(sub.precursor_mz.values.astype(np.float64), sub.adduct.values)
        nm = nm[np.isfinite(nm)]
        if not len(nm):
            continue
        target = float(np.median(nm))
        spectra = []
        for r in sub.itertuples():
            ce = r.collision_energy_ev
            ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
            spectra.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                                mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct, prec=float(r.precursor_mz),
                                ce=float(ce_arr.mean()) if len(ce_arr) else np.nan, ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
        try:
            z = pcore.molecule_logits(bank, spectra)
        except Exception as e:
            log('logits error', repr(e)[:120]); z = None
        if z is None:
            continue
        tol = target * 10e-6
        a = np.searchsorted(pmass, target - tol, 'left'); b = np.searchsorted(pmass, target + tol, 'right')
        if b <= a:
            tol = target * 30e-6
            a = np.searchsorted(pmass, target - tol, 'left'); b = np.searchsorted(pmass, target + tol, 'right')
        keep = pkeys[a:b] != ik2key[ik]
        best = float('nan')
        if b > a and keep.any():
            F = np.unpackbits(np.asarray(pfp[a:b]), axis=1)[:, :nbits].astype(np.float64)[keep]
            best = float((F @ z.astype(np.float64)).max())
        mid = 'g_' + ik
        gmeta[mid] = dict(ik14=ik, key=ik2key[ik], target=target, best_pool_fz=best, n_spec=len(spectra),
                          n_timstof=int((sub.ingest_lib == 'enveda-180').sum()),
                          adducts=';'.join(sorted(set(sub.adduct))))
        tasks.append((mid, target, z, ik, ik2key[ik]))
        if len(tasks) % 50 == 0:
            log('logits', len(tasks))
    log('logits done', len(tasks))
    del bank
    import multiprocessing as mp
    rows, metas = [], []
    deadline = T0 + CFG['BUDGET_S']
    # fork, as production pc_runner does (Kaggle scripts run inside Jupyter, so spawn cannot pickle __main__ functions)
    with mp.get_context(os.environ.get('PC_DUMP_MP', 'fork')).Pool(CFG['WORKERS'], initializer=init,
                                     initargs=(pc_dir, os.path.join(pool_dir, 'fp_bits.npy'),
                                               os.path.join(pool_dir, 'pool_meta.parquet'), v3code, pop_dir,
                                               drop_path)) as P:
        for k, (g, rs) in enumerate(P.imap_unordered(probe, tasks, chunksize=1)):
            g.update(gmeta[g['mid']])
            metas.append(g); rows.extend(rs)
            if (k + 1) % 50 == 0:
                log('probed', k + 1, '/', len(tasks))
                pd.DataFrame(rows).to_parquet(os.path.join(WORK, f'pc_groups_{SHARD}.parquet'), index=False)
                pd.DataFrame(metas).to_parquet(os.path.join(WORK, f'pc_groups_{SHARD}_meta.parquet'), index=False)
            if time.time() > deadline:
                log('budget reached'); P.terminate(); break
    pd.DataFrame(rows).to_parquet(os.path.join(WORK, f'pc_groups_{SHARD}.parquet'), index=False)
    M = pd.DataFrame(metas)
    M.to_parquet(os.path.join(WORK, f'pc_groups_{SHARD}_meta.parquet'), index=False)
    log('DONE molecules', len(M), 'rows', len(rows),
        '| truth in window', int(M.truth_in_window.sum()) if len(M) else 0,
        '| truth in shortlist', int(M.truth_in_short.sum()) if len(M) else 0)


def spectra_of(sub):
    out = []
    for r in sub.itertuples():
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        out.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                        mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct, prec=float(r.precursor_mz),
                        ce=float(ce_arr.mean()) if len(ce_arr) else np.nan, ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    return out


def run_parallel(mols, chem, pcore, bank, pmass, pkeys, pfp, nbits, nat_keys, ik2key, initargs):
    """Big-host mode (TPU VM, 224 CPUs): logits + pool best f.z + probe all in forked workers; part files every FLUSH."""
    import multiprocessing as mp
    import pandas as pd
    _P.update(pcore=pcore, bank=bank, pmass=pmass, pkeys=pkeys, pfp=pfp, nbits=nbits)
    tasks, gmeta = [], {}
    for ik, sub in mols:
        nm = chem.neutral_mass(sub.precursor_mz.values.astype(np.float64), sub.adduct.values)
        nm = nm[np.isfinite(nm)]
        if not len(nm):
            continue
        mid = 'g_' + ik
        gmeta[mid] = dict(ik14=ik, key=ik2key[ik], target=float(np.median(nm)), n_spec=len(sub),
                          n_timstof=int((sub.ingest_lib == 'enveda-180').sum()),
                          adducts=';'.join(sorted(set(sub.adduct))), is_np=bool(ik2key[ik] in nat_keys))
        tasks.append((mid, ik, ik2key[ik], gmeta[mid]['target'], spectra_of(sub)))
    log('tasks', len(tasks), 'workers', CFG['WORKERS'])
    rows, metas, part, done = [], [], 0, 0
    deadline = T0 + CFG['BUDGET_S']

    def flush():
        nonlocal rows, metas, part
        if metas:
            pd.DataFrame(rows).to_parquet(os.path.join(WORK, f'pc_groups_{SHARD}p{part:03d}.parquet'), index=False)
            pd.DataFrame(metas).to_parquet(os.path.join(WORK, f'pc_groups_{SHARD}p{part:03d}_meta.parquet'), index=False)
            part += 1
        rows, metas = [], []

    n_win = n_short = 0
    with mp.get_context('fork').Pool(CFG['WORKERS'], initializer=init, initargs=initargs) as P:
        for r in P.imap_unordered(full, tasks, chunksize=1):
            done += 1
            if r is not None:
                g, rs = r
                g.update(gmeta[g['mid']])
                metas.append(g); rows.extend(rs)
                n_win += int(g['truth_in_window']); n_short += int(g['truth_in_short'])
            if done % CFG['FLUSH'] == 0:
                flush()
                log('probed', done, '/', len(tasks), '| truth in window', n_win, '| in shortlist', n_short)
            if time.time() > deadline:
                log('budget reached'); P.terminate(); break
    flush()
    log('DONE molecules', done, 'parts', part, '| truth in window', n_win, '| truth in shortlist', n_short)


if __name__ == '__main__':
    main()
