_SHARD = 1
_NSHARD = 2
PROBE_CORE2_SRC = '"""P_pubchem probe core (lever 3). Embedded verbatim into the Kaggle notebook (written to /kaggle/working and imported,\nso worker processes can import it) and imported directly by the local smoke test.\n\nPer molecule:\n  1. f.z logits of the A+B FPNet ensemble, exactly like Engine.model_logits: z = 0.5 * (mean per-spectrum logits +\n     mean per-polarity merged-spectrum logits); models averaged inside ModelBank.\n  2. PubChem window: +-10 ppm around the target neutral mass (median over the molecule\'s spectra), no subsampling.\n  3. pass 1 (src/casmi/pubchem.py tier): partial f.z on the ECFP4 block of the selected bits, keep top PC_N1 = 1000.\n  4. pass 2: full selected-bit fingerprints, full f.z, sort descending.\n  5. walk down the f.z order, compute the metric score key (tautomer-canonical InChIKey14); keep a structure only if\n     its key is NOT in the candidate pool (train U COCONUT) and not already listed; stop at 25.\n  An empty list becomes the single \'CCO\' fallback (never padded).\nReading: sum of reciprocal ranks of PubChem-only truths / ~130 public molecules.\n"""\nfrom __future__ import annotations\n\nimport os\nimport time\n\nimport numpy as np\n\nPC_N1 = int(os.environ.get(\'CASMI_PC_N1\', 5000))   # ours: overridable from CFG[\'PC_N1\']\nPPM = 10.0\nK = int(os.environ.get(\'CASMI_PC_K\', 25))   # ours: list depth, raised for PC_JOIN_N\n\n_W = {}\n\n\n# ------------------------------------------------------------------------------------------ model part (main process)\ndef molecule_logits(bank, spectra):\n    """spectra: list of dict(mz, it, mode, adduct, prec, ce, ce_n). Returns z_avg (nbits,) float32 or None."""\n    from casmi import chem, fpnet\n    from casmi.spectra import merge_spectra\n    items_s = []\n    for s in spectra:\n        pm, pi = fpnet.prep_peaks(s[\'mz\'], s[\'it\'], s[\'prec\'])\n        ce_ok = s[\'ce\'] is not None and not np.isnan(s[\'ce\'])\n        items_s.append(dict(mz=pm, it=pi, prec=float(s[\'prec\']), adduct_ix=chem.adduct_index(s[\'adduct\']),\n                            ce=float(s[\'ce\']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,\n                            n_merged=min(int(s.get(\'ce_n\', 1)), 8), mode=float(s[\'mode\'])))\n    items_m = []\n    for md in (1, -1):\n        grp = [s for s in spectra if s[\'mode\'] == md]\n        if not grp:\n            continue\n        mm, ii = merge_spectra([(s[\'mz\'], s[\'it\']) for s in grp])\n        prec = float(np.median([s[\'prec\'] for s in grp]))\n        pm, pi = fpnet.prep_peaks(mm, ii, prec)\n        ces = [s[\'ce\'] for s in grp if s[\'ce\'] is not None and not np.isnan(s[\'ce\'])]\n        adducts = [s[\'adduct\'] for s in grp]\n        ad = max(adducts, key=adducts.count)          # deterministic tie-break (first occurrence)\n        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),\n                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,\n                            n_merged=min(sum(max(1, int(s.get(\'ce_n\', 1))) for s in grp), 8), mode=float(md)))\n    if not items_s:\n        return None\n    zs, _ = bank.logits_el(items_s)\n    zm, _ = bank.logits_el(items_m)\n    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)\n\n\n# ------------------------------------------------------------------------------------------ PubChem part (workers)\ndef init_worker(pc_dir, bits_path, pool_meta_path, code_dir=None):\n    import sys\n    if code_dir and code_dir not in sys.path:\n        sys.path.insert(0, code_dir)\n    import pandas as pd\n    from casmi import chem\n    _W[\'chem\'] = chem\n    _W[\'mass\'] = np.load(os.path.join(pc_dir, \'pc_mass.npy\'), mmap_mode=\'r\')\n    _W[\'off\'] = np.load(os.path.join(pc_dir, \'pc_off.npy\'), mmap_mode=\'r\')\n    _W[\'buf\'] = np.load(os.path.join(pc_dir, \'pc_smiles.npy\'), mmap_mode=\'r\')\n    bits = np.load(bits_path)\n    _W[\'bits\'] = bits\n    _W[\'sel_e\'] = np.where(bits < 4096)[0]\n    _W[\'raw_e\'] = bits[_W[\'sel_e\']]\n    _W[\'pool_keys\'] = set(pd.read_parquet(pool_meta_path, columns=[\'key\']).key.values.tolist())\n    _drop = os.environ.get(\'CASMI_DROP_KEYS\')      # ours (EXP002 dbdrop validation): these keys count as NOT in the\n    if _drop and os.path.exists(_drop):            # pool, so the PubChem channel may return them; unset = unchanged\n        _W[\'pool_keys\'] -= set(open(_drop).read().split())\n    r = chem._rdkit()\n    _W[\'ecfp4\'] = r[\'gen\'].GetMorganGenerator(radius=2, fpSize=4096)\n    _W[\'Chem\'] = r[\'Chem\']\n\n\ndef _window(target):\n    tol = target * PPM * 1e-6\n    a = int(np.searchsorted(_W[\'mass\'], target - tol, \'left\')); b = int(np.searchsorted(_W[\'mass\'], target + tol, \'right\'))\n    off = np.asarray(_W[\'off\'][a:b + 1]).astype(np.int64)\n    if b <= a:\n        return []\n    raw = bytes(_W[\'buf\'][off[0]:off[-1]])\n    base = off[0]\n    return [raw[off[i] - base:off[i + 1] - base].decode(\'ascii\') for i in range(b - a)]\n\n\ndef probe_one(task):\n    """task = (molecule_id, target_mass, z (nbits,) float32). Returns (molecule_id, [smiles], [f.z], [score keys], diag dict)."""\n    mid, target, z = task\n    t0 = time.time()\n    chem = _W[\'chem\']; Chem = _W[\'Chem\']; gen = _W[\'ecfp4\']\n    smis = _window(float(target))\n    n = len(smis)\n    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0)\n    if n == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    raw_e = _W[\'raw_e\']; z_e = z[_W[\'sel_e\']].astype(np.float32)\n    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)\n    for i, s in enumerate(smis):\n        m = Chem.MolFromSmiles(s)\n        if m is None:\n            continue\n        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True\n    sc1 = E @ z_e\n    sc1[~ok] = -np.inf\n    n1 = min(PC_N1, int(ok.sum()))\n    diag[\'n_pass1\'] = n1\n    if n1 == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]\n    bits = _W[\'bits\']\n    fz, idx = [], []\n    for i in top1:\n        fp = chem.raw_fingerprint(smis[i])\n        if fp is None:\n            continue\n        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))\n    diag[\'n_pass2\'] = len(idx)\n    order = np.argsort(-np.asarray(fz), kind=\'stable\')\n    out, out_fz, out_k, seen = [], [], [], set()\n    for o in order:\n        s = smis[idx[o]]\n        k = chem.score_key(s)\n        diag[\'n_keyed\'] += 1\n        if k is None or k in seen:\n            continue\n        seen.add(k)\n        if k in _W[\'pool_keys\']:\n            diag[\'n_in_pool\'] += 1\n            continue\n        out.append(s); out_fz.append(float(fz[o])); out_k.append(k)\n        if len(out) >= K:\n            break\n    diag[\'n_listed\'] = len(out)\n    diag[\'secs\'] = time.time() - t0\n    return mid, out, out_fz, out_k, diag\n\n# ==== ours: PubChem-channel popularity prior, from wangpenghua\'s public notebook casmi26-v29-fusion-pop-glmh\n# (Apache-2.0, \'v17 patch\'), renamed so the original probe stays the default; active only when\n# CASMI_POP_DIR is set and CASMI_POP_LAM > 0 (CFG[\'PC_POP_LAM\']). ====\n\n# ---- v17 patch: popularity prior (log1p SID + log1p PMID from PubChem, mapped onto this store by stereo-stripped SMILES) ----\n_POP_DIR = os.environ.get(\'CASMI_POP_DIR\'); _POP_LAM = float(os.environ.get(\'CASMI_POP_LAM\', \'0\')); _POP_UNION = int(os.environ.get(\'CASMI_POP_UNION\', \'0\'))\n_init_worker0 = init_worker\n_probe_one0 = probe_one\n\n\ndef init_worker_pop(pc_dir, bits_path, pool_meta_path, code_dir=None):\n    _init_worker0(pc_dir, bits_path, pool_meta_path, code_dir)\n    if _POP_DIR:\n        ls = np.load(os.path.join(_POP_DIR, \'pc_lsid.npy\'), mmap_mode=\'r\')\n        lp = np.load(os.path.join(_POP_DIR, \'pc_lpmid.npy\'), mmap_mode=\'r\')\n        if len(ls) == len(_W[\'mass\']) == len(lp):      # ours: arrays must be row-aligned with the PubChem tier\n            _W[\'ls\'], _W[\'lp\'] = ls, lp\n        else:\n            print(\'popularity arrays not aligned with the PubChem tier -> prior off\', len(ls), len(_W[\'mass\']), flush=True)\n\n\ndef probe_one_pop(task):\n    mid, target, z = task\n    t0 = time.time()\n    chem = _W[\'chem\']; Chem = _W[\'Chem\']; gen = _W[\'ecfp4\']\n    tol = float(target) * PPM * 1e-6\n    a0 = int(np.searchsorted(_W[\'mass\'], float(target) - tol, \'left\'))\n    smis = _window(float(target))\n    n = len(smis)\n    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0, fz_top=None)\n    if n == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    raw_e = _W[\'raw_e\']; z_e = z[_W[\'sel_e\']].astype(np.float32)\n    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)\n    for i, s in enumerate(smis):\n        m = Chem.MolFromSmiles(s)\n        if m is None:\n            continue\n        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True\n    sc1 = E @ z_e\n    sc1[~ok] = -np.inf\n    n1 = min(PC_N1, int(ok.sum()))\n    diag[\'n_pass1\'] = n1\n    if n1 == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]\n    use_pop = (\'ls\' in _W) and _POP_LAM > 0\n    pop = (np.asarray(_W[\'ls\'][a0:a0 + n], np.float32) + np.asarray(_W[\'lp\'][a0:a0 + n], np.float32)) if use_pop else np.zeros(n, np.float32)\n    if use_pop and _POP_UNION > 0:\n        pp = np.where(ok, pop, -np.inf); ku = min(_POP_UNION, int(ok.sum()))\n        top1 = np.union1d(top1, np.argpartition(-pp, ku - 1)[:ku])\n    bits = _W[\'bits\']\n    fz, idx = [], []\n    for i in top1:\n        fp = chem.raw_fingerprint(smis[i])\n        if fp is None:\n            continue\n        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))\n    diag[\'n_pass2\'] = len(idx)\n    if not idx:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    fz = np.asarray(fz, np.float64); idx = np.asarray(idx)\n    keyc = {}\n    def key(j):\n        if j not in keyc:\n            keyc[j] = chem.score_key(smis[idx[j]]); diag[\'n_keyed\'] += 1\n        return keyc[j]\n    for j in np.argsort(-fz, kind=\'stable\'):        # gate quantity = v16\'s pc_fz[0] (best non-pool structure by raw f.z)\n        k = key(j)\n        if k is not None and k not in _W[\'pool_keys\']:\n            diag[\'fz_top\'] = float(fz[j]); break\n    zf = (fz - fz.mean()) / (fz.std() + 1e-9)\n    sc = zf + _POP_LAM * pop[idx]\n    order = np.argsort(-sc, kind=\'stable\')\n    out, out_s, out_k, seen = [], [], [], set()\n    for j in order:\n        k = key(j)\n        if k is None or k in seen:\n            continue\n        seen.add(k)\n        if k in _W[\'pool_keys\']:\n            diag[\'n_in_pool\'] += 1\n            continue\n        out.append(smis[idx[j]]); out_s.append(float(sc[j])); out_k.append(k)\n        if len(out) >= K:\n            break\n    diag[\'n_listed\'] = len(out)\n    diag[\'secs\'] = time.time() - t0\n    return mid, out, out_s, out_k, diag\n\nif _POP_DIR and _POP_LAM > 0:                 # ours: switch the channel over to the popularity variants\n    init_worker, probe_one = init_worker_pop, probe_one_pop\n\n\n# ==== ours (EXP002 S1): learned PubChem-tier ranker. Active only when CASMI_S1_MODELS is set (glob of tree json files,\n# s1_feats.export_trees of the EXP/EXP002/pc_ranker/train_s1.py LightGBM models) on top of the popularity variant. Candidate set and features mirror\n# pc_dump.probe: per metric key its best-f.z shortlist row, keys not in the pool, top S1_K_FZ by f.z U top S1_K_POP\n# by popularity. Keys are computed lazily (fz walk + popularity walk) instead of for the whole shortlist, which keeps\n# the cost near the original probe. The returned scores are the original score distribution re-assigned in S1 order,\n# so downstream ICE/GLACIER re-ranks keep their scale and the gate (fz_top) is unchanged. ====\n_S1_MODELS = os.environ.get(\'CASMI_S1_MODELS\')\nS1_K_FZ = int(os.environ.get(\'CASMI_S1_K_FZ\', 150)); S1_K_POP = int(os.environ.get(\'CASMI_S1_K_POP\', 50))\n\n\n_s1_base_init = globals().get(\'init_worker_pop\', init_worker)   # vendor: init_worker_pop; v18 embed: its init_worker\n_s1_base_probe = globals().get(\'probe_one_pop\', probe_one)\n\n\ndef init_worker_s1(pc_dir, bits_path, pool_meta_path, code_dir=None):\n    import glob as _g\n    _s1_base_init(pc_dir, bits_path, pool_meta_path, code_dir)\n    try:\n        for k in (\'lpatent\', \'np\', \'cid\'):\n            _W[\'s1_\' + k] = np.load(os.path.join(_POP_DIR, f\'pc_{k}.npy\'), mmap_mode=\'r\')\n            assert len(_W[\'s1_\' + k]) == len(_W[\'mass\']), k\n        import json as _json\n        import s1_feats                              # numpy trees: lightgbm/OpenMP deadlocks in forked workers (c006 v1)\n        _W[\'s1_models\'] = [s1_feats.TreeModel(_json.load(open(p))) for p in sorted(_g.glob(_S1_MODELS))]\n        assert _W[\'s1_models\'], _S1_MODELS\n        _W[\'s1_feats\'] = _W[\'s1_models\'][0].feature_name()\n        assert \'ls\' in _W\n    except Exception as e:                          # S1 off in this worker: production probe, never a dead channel\n        print(\'S1 init failed -> production probe\', repr(e)[:200], flush=True)\n        _W[\'s1_off\'] = True\n\n\ndef probe_one_s1(task):\n    if _W.get(\'s1_off\'):\n        return _s1_base_probe(task[:3])\n    mid, target, z, best_pool_fz = task\n    t0 = time.time()\n    import pandas as pd\n    import s1_feats\n    chem = _W[\'chem\']; Chem = _W[\'Chem\']; gen = _W[\'ecfp4\']\n    tol = float(target) * PPM * 1e-6\n    a0 = int(np.searchsorted(_W[\'mass\'], float(target) - tol, \'left\'))\n    smis = _window(float(target))\n    n = len(smis)\n    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0, fz_top=None, s1=0)\n    if n == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    raw_e = _W[\'raw_e\']; z_e = z[_W[\'sel_e\']].astype(np.float32)\n    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)\n    for i, s in enumerate(smis):\n        m = Chem.MolFromSmiles(s)\n        if m is None:\n            continue\n        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True\n    sc1 = E @ z_e\n    sc1[~ok] = -np.inf\n    n1 = min(PC_N1, int(ok.sum()))\n    diag[\'n_pass1\'] = n1\n    if n1 == 0:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]\n    pop = np.asarray(_W[\'ls\'][a0:a0 + n], np.float32) + np.asarray(_W[\'lp\'][a0:a0 + n], np.float32)\n    pp = np.where(ok, pop, -np.inf); ku = min(_POP_UNION or 200, int(ok.sum()))\n    top1 = np.union1d(top1, np.argpartition(-pp, ku - 1)[:ku])\n    bits = _W[\'bits\']\n    fz, idx = [], []\n    for i in top1:\n        fp = chem.raw_fingerprint(smis[i])\n        if fp is None:\n            continue\n        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))\n    diag[\'n_pass2\'] = len(idx)\n    if not idx:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    fz = np.asarray(fz, np.float64); idx = np.asarray(idx)\n    keyc = {}\n    def key(j):\n        if j not in keyc:\n            keyc[j] = chem.score_key(smis[idx[j]]); diag[\'n_keyed\'] += 1\n        return keyc[j]\n    zf = (fz - fz.mean()) / (fz.std() + 1e-9)\n    sc = zf + _POP_LAM * pop[idx]\n    best = {}                                       # key -> its best-f.z shortlist position (j)\n    seen_pool = set()\n    for j in np.argsort(-fz, kind=\'stable\'):\n        k = key(j)\n        if k is None or k in best or k in seen_pool:\n            continue\n        if k in _W[\'pool_keys\']:\n            seen_pool.add(k); diag[\'n_in_pool\'] += 1\n            continue\n        if diag[\'fz_top\'] is None:\n            diag[\'fz_top\'] = float(fz[j])\n        best[k] = j\n        if len(best) >= S1_K_FZ:\n            break\n    npop = 0\n    for j in np.argsort(-pop[idx], kind=\'stable\'):\n        if npop >= S1_K_POP:\n            break\n        k = key(j)\n        if k is None or k in seen_pool or k in _W[\'pool_keys\']:\n            continue\n        if k not in best:\n            best[k] = j\n        npop += 1\n    if not best:\n        diag[\'secs\'] = time.time() - t0\n        return mid, [], [], [], diag\n    keys = list(best); js = np.asarray([best[k] for k in keys], np.int64)\n    f = fz[js]\n    fzr = (-f).argsort(kind=\'stable\').argsort()\n    r = a0 + idx[js]\n    rows = pd.DataFrame(dict(mid=mid, smiles=[smis[idx[j]] for j in js], fz=f, fz_rank=fzr,\n                             part=sc1[idx[js]].astype(np.float64), lsid=np.asarray(_W[\'ls\'][r], np.float64),\n                             lpmid=np.asarray(_W[\'lp\'][r], np.float64),\n                             lpatent=np.asarray(_W[\'s1_lpatent\'][r], np.float64),\n                             npbits=np.asarray(_W[\'s1_np\'][r]).astype(np.int64), has_cid=np.asarray(_W[\'s1_cid\'][r]) > 0))\n    meta = pd.DataFrame([dict(mid=mid, fz_mean=float(fz.mean()), fz_std=float(fz.std()), best_pool_fz=best_pool_fz,\n                              n_window=n, n_short=len(idx))])\n    try:\n        X = s1_feats.build_features(rows, meta)[_W[\'s1_feats\']].astype(float)\n        s1 = np.mean([b.predict(X) for b in _W[\'s1_models\']], axis=0)\n        order = np.argsort(-s1, kind=\'stable\')[:K]\n        diag[\'s1\'] = 1\n    except Exception as e:                          # fall back to the production order on any feature/model error\n        diag[\'s1_error\'] = repr(e)[:200]\n        order = np.argsort(-sc[js], kind=\'stable\')[:K]\n    top = int(np.argmax(sc[js]))                    # v18 gate quantities stay those of the production top item\n    diag[\'S\'] = float(sc[js][top]); diag[\'top_pop\'] = float(pop[idx[js[top]]])\n    vals = np.sort(sc[js])[::-1][:len(order)]       # original score distribution, re-assigned in S1 order\n    out = [smis[idx[js[q]]] for q in order]; out_k = [keys[q] for q in order]; out_s = [float(v) for v in vals]\n    diag[\'n_listed\'] = len(out)\n    diag[\'secs\'] = time.time() - t0\n    return mid, out, out_s, out_k, diag\n\nif _S1_MODELS and _POP_DIR and _POP_LAM > 0:  # ours: S1 on top of the popularity channel\n    init_worker, probe_one = init_worker_s1, probe_one_s1\n'
EXCLUDE_IK14 = ['ACRGNQCNIGRVMA', 'ADQWZZPCGOXVIC', 'AERWTVOXUHXGAE', 'AEYUKLGVHVHAGC', 'AKFIXMYXISUTAF', 'AMHOAZHBZTUXEP', 'AOSOHBROROWIHR', 'APODVSVTRILENH', 'AQFSCHZBYWUHCK', 'AQOXEJNYXXLRQQ', 'AYPLIOBOODCTDR', 'BCXXBFMWUYYHIF', 'BDWXGEIHUXSMQS', 'BJELTSYBAHKXRW', 'BJNLLBUOHPVGFT', 'BOCUVDNZFZFUED', 'BRTLKRNVNFIOPJ', 'BVIXPBFQDINHQZ', 'BZUOLYMOFNKIJQ', 'CABVTRNMFUVUDM', 'CDLVFVFTRQPQFU', 'CDXFCVVUIBFQQB', 'CEMXHAPUFJOOSV', 'CFAJIMXUZRPYDP', 'CFKMVGJGLGKFKI', 'CILLXFBAACIQNS', 'CJPQIRJHIZUAQP', 'CKSJXOVLXUMMFF', 'CLKIYIWKKBDFBS', 'COCYGNDCWFKTMF', 'COZGVWWQELXCSX', 'CULOSTKKOWNTPX', 'CXOLVKMMHKZPPM', 'CZGUSIXMZVURDU', 'DHAXSUMTBBBFBJ', 'DHYLZDVDOQLEAQ', 'DQDAYGNAKTZFIW', 'DRNCLLOPWVCWGB', 'DTDSAWVUFPGDMX', 'DTZRNHXICQIDQQ', 'DWHWGYILIWWFAI', 'DXYUAIFZCFRPTH', 'DYARIVMCYYQNNQ', 'DYCBCGZSPKZVRY', 'DZFZXPPHBWCXPQ', 'FBOZXECLQNJBKD', 'FBPINGSGHKXIQA', 'FDGQSTZJBFJUBT', 'FDULCEKAOVWBTQ', 'FLKPEMZONWLCSK', 'FPGSEBKFEJEOSA', 'FQGNKSXLEDAGFC', 'FQUDJJZUNNQPPW', 'FQWLMRXWKZGLFI', 'FUTHBNRZCFKVQZ', 'FVJZICDDDAWZPV', 'GFBKORZTTCHDGY', 'GLVVKKSPKXTQRB', 'GNISQJGXJIDKDJ', 'GNUBOQVVIAMPSG', 'GQIJYUMTOUBHSH', 'GUWANAIOLGNGNK', 'GXAHXPDRXNWFIX', 'HGXFBVDWWKPUKZ', 'HJJPJSXJAXAIPN', 'HLVVITIHAZBPKB', 'HNJZOHHIXSIJFG', 'HOTNRZRMYIRTPN', 'HPHUVLMMVZITSG', 'HPYDSVWYXXKHRD', 'HWIGZMADSFQMOI', 'HXHKKYNHNQVAAX', 'IBRKLUSXDYATLG', 'IDMNDTVGFAYTCQ', 'IDUNGWJLADYQNW', 'IEXUUTBAKJZBHY', 'IFJOEEYQNQPPHO', 'IGYLPKLXFDOQGM', 'IKBDZTUBAQMHJD', 'IKROECYDDLFKEA', 'ILFXTFOFBZONOR', 'IPWKGIFRRBGCJO', 'IPXPVEJAQOLVSV', 'IQWXFMQSQNSHKI', 'IRQXZTBHNKVIRL', 'ITAJSGQMWYFBGD', 'IVOODSRSVJPWLY', 'JDCUZDZHEYRJMU', 'JEKNPVYFNMZRJG', 'JFDDFGLNZWNJTK', 'JFOZKMSJYSPYLN', 'JICVQXRGWUXWMP', 'JJGJURLQFWNLSP', 'JLICHNCFTLFZJN', 'JTVPZMFULRWINT', 'JXWAQRJFONLTSI', 'KAJMZANRKFVVKV', 'KDCGOANMDULRCW', 'KKASQLHJLDPKHK', 'KQJGPGHQDDZVHJ', 'KQTSQSVDAUIWJH', 'KSMVZQYAVGTKIV', 'KTUXFHGUHYRDNF', 'KUASSSAVQTUJGE', 'KVUHRGCWHSLKBK', 'KYGZCKSPAKDVKC', 'LBCSKUSUYQVKDB', 'LCHMSLHVXVQJDG', 'LCTYGGXMQYUYHL', 'LDZJXIQSQMRKGI', 'LJNNQVFOVQWDMN', 'LJWPEDHNPDOGIV', 'LKFKLNVRGGOAKP', 'LKSFITIHGZYUMQ', 'LLLXKOHOTQDYHM', 'LNCSQEMUTCXCFO', 'LVLZQWAKRNUKIL', 'LWJWHWGMUBQMKG', 'LZXXRASHAINSDN', 'MFOKOKHNSVUKON', 'MIJYXULNPSFWEK', 'MMXRVDKVOINEFC', 'MPEKURMZTPLRQE', 'MPJBVZKNLCGQHF', 'MQDRUGPJOPOTJB', 'MQEPWBMWFIVRPS', 'MZRUKYPBLUTZDF', 'NAEZQNRJBHPTCW', 'NAMBJCHNETWBCH', 'NFNVDJGXRFEYTK', 'NGGYSPUAKQMTNP', 'NLEBIOOXCVAHBD', 'NNPPLRJHBQPBAQ', 'NPNDUIMQBJIGQS', 'NPUXQAACUNUHIX', 'NQAIVVRCFAMKLM', 'NRFICHYLZGZDAG', 'NRLYXUSZNSYAJC', 'OCUJLLGVOUDECM', 'ODXHCQRPIURWTJ', 'OJPLCPBWIQWABI', 'OKUGUNDXBGUFPA', 'ONEVFKLUHNNRNQ', 'OQIOHYHRGZNZCW', 'OTCCIMWXFLJLIA', 'OWWJIYCJJLVSON', 'OYSKVILZFAAMME', 'OZKTVDIYALBSMA', 'OZMHKRBQDGOIDU', 'PCNVPYXJHIVHBW', 'PLFFUZALKUXPFW', 'QBKPRNCJBCIRJE', 'QCGYEFHYQACXPY', 'QKDHVEHKHGYWMD', 'QLZMOQILAYMPIF', 'QMBUCWVILCOIEG', 'QSAJFYGMYZDTSH', 'QUKGYYKBILRGFE', 'QWLHSFULTXXQLE', 'QYYCNBNXSCGWDD', 'QZMAEYDIHWEEAF', 'RAHBGWKEPAQNFF', 'RDCGCASRUKHMQH', 'RFWUSNKOJMKNAK', 'RJZFGBNKPOVCHQ', 'RKHXDCVAPIMDMG', 'RLDKFJHHHPZZSZ', 'RLTDMRMWVUCOAI', 'RNDZBENGSPMLSC', 'RNXZPKOEJUFJON', 'RPWYCEBUPDNVLU', 'RRZXIRBKKLTSOM', 'RXDMAYSSBPYBFW', 'RXWXPKXKJZHTEJ', 'RYBHZNMPMHOBAR', 'SBXFNAPGWOTRJF', 'SFHGIKBNUCLDBR', 'SGEUEXJZQFSBNX', 'SJOXOZFIJKNJKJ', 'SLFGIOIONGJGRT', 'SQVRJYDIVLDZDD', 'SVJMLYUFVDMUHP', 'TUGFYHINOTVYSA', 'TXJZRSRTYPUYRW', 'UHBYWPGGCSDKFX', 'UJCGYTCAMOHYCG', 'UJLXYODCHAELLY', 'UKAUYVFTDYCKQA', 'UQOQENZZLBSFKO', 'UVZZDDLIOJPDKX', 'UWBDLNOCIDGPQE', 'UWFFHFCGOLUSSJ', 'UWKQSNNFCGGAFS', 'UWSMKYBKUPAEJQ', 'VITQCDLNBVTCJS', 'VMBPWANOQIHTJG', 'VNERDJKKLMBZTG', 'VNOYUJKHFWYWIR', 'VNQRSFQBEKLVHZ', 'VOUDTVRGPAGHGA', 'VPDGQGZVNVFJGD', 'VUNSQJRBLNQFPQ', 'VVGAQVZLAQTOFF', 'WCDWBPCFGJXFJZ', 'WGZDBVOTUVNQFP', 'WIDIORLKUZCAMX', 'WKEDVNSFRWHDNR', 'WKXVAXOSIPTXEC', 'WLYFADQAJKNNQG', 'WNZQDUSMALZDQF', 'WOXWUZCRWJWTRT', 'WSGPLSDARZNMCW', 'WUHNUKMYHIABFE', 'WVMUCBHSEHBMKA', 'WWIDEZOUVSJVHS', 'WWZKQHOCKIZLMA', 'WXEMUKVRWINVJS', 'XAUGWFWQVYXATQ', 'XCEIXRWKIFQZDC', 'XJIPREFALCDWRQ', 'XKQKXKRCMAJADR', 'XLKQWAMTMYIQMG', 'XMLSXPIVAXONDL', 'XMVQWNRDPAAMJB', 'XNPGJLFSSITLAB', 'XPYGWWVHYLRURU', 'XQPQKPDEDMGAPV', 'XWOLWJSHOPYCNG', 'XXUXXCZCUGIGPP', 'YAVQULWQXQRTKS', 'YFRCIZKNEWNNHS', 'YFSJBBMDQKSVOR', 'YGOKCUTVSFRDFI', 'YIWJEBPTHXRHQF', 'YQIWCUKZIPUVPY', 'YSGVSTJGBYXXIM', 'YYCQDSISASSAEO', 'YYZUSRORWSJGET', 'ZGJXYRPLBATJNC', 'ZHYQCBCBTQWPLC', 'ZOJAINJCZSVZGW', 'ZSVLMDBFFSSVAK', 'ZXONBNBMIDUHPG', 'ZYCPOFCEARIARF']
_POPULATION = 'hold180'
_WORKERS = 4
_BUDGET_H = 11.0
ONLY_IK14 = ['AAEXJJJJCYQENT', 'AAOYXIZXGVTIAX', 'AARVOUIICJIUNK', 'AAXMAXPYDWMTEN', 'ABBASJBPLRZJNW', 'ABYKOULJQNOOPL', 'ABZZLPUCKQPYBY', 'ACEHMIVPBWYZEK', 'ADAMCXGRDCKZBB', 'ADCUKXVXBPJRMW', 'ADVRYFJOUFBWSU', 'AFTNGCWUAKGZJR', 'AFWJTQXSNXFEGD', 'AGASGCZVXPTGPZ', 'AGGVFGCXRWLKPI', 'AGPGLPRCLSCDMU', 'AGUQZRZNIKAANB', 'AGXINGQHGZGLBP', 'AHHAHBNKYVELPQ', 'AHHFJJPQVWXEEH', 'AHMBTTSDZHOPQO', 'AJEVONYUTSLOJF', 'AJHIDUXATKCLLS', 'AJJHFYCIKKXFMP', 'AJWZSLTVUCRMPY', 'AKIYEOHMDICECR', 'ALKTXBDTYORZCN', 'AMCMBQLSZREKCG', 'AMKZDUUQMQHZPA', 'AMQXGJFYHUHCKC', 'AMTHPVASDKQHKX', 'ANBAMGSIJGZSOV', 'ANIMUHOUSRGVQI', 'ANKVTNBPLSHDRV', 'ANVSNPTVLJOULF', 'ANWSRIMJUPPAEQ', 'ANYTWNPTVLBXEP', 'AOSVGYILALDMJL', 'APFBHFOFUFRLSW', 'APKPJUJGVIZWGT', 'APOGKRTZTRBTRN', 'AQLNYJQXQFCVRF', 'AQNAFUSUWLVFQB', 'AQZMNDMRTOVWPH', 'ARFDFAQYDOAQRT', 'ARMDYAIVBBQYAZ', 'ARVHXJWQTVRPCA', 'ASJBIUIAYDMQFA', 'ASZYHQDKNYWOEO', 'ATQGGLJMCVYBKR', 'ATVPKEDZGNDQOH', 'AWPIKVZASCGPCR', 'AXRSTFRKCNHMMQ', 'AYRYPBFRHGZIIN', 'AYXXAZFPAUGKDG', 'AZQFAILLFGODCQ', 'AZWOHKMSFQHZKV', 'AZWUAVFYNXETSY', 'AZZXASAEYAGPMJ', 'BBRRNQCPZVZOOF', 'BCVDCWFASXUBDI', 'BDHHBLNSPMXIIT', 'BDISMLGKECMVDS', 'BEHFCQJULRODSU', 'BEXQPIQQDMZBLA', 'BFGCDSPWNIKHKQ', 'BFRSIGKWKCEFHN', 'BFXPGNPHTQYFTO', 'BGLTWVVMYPTJQI', 'BGPQHWHSOKCNGB', 'BGYQFETXBGXAJS', 'BHEHRJOGPYZBNA', 'BHZZPLAKEXMFDU', 'BJIDKPVJIIQSDR', 'BLMVYQSENYFATR', 'BMSOXHCHOFIPQB', 'BMYPXTAURPTFSZ', 'BNCQMKXVNPZZRT', 'BNGMBDYJPZKOKF', 'BNZGTVGMTLDVRH', 'BOBBZMAJUYBYJE', 'BOXKBVKWPYICMV', 'BPGBJLJSORHBBK', 'BPJHBHYSGVWAQX', 'BPTJQIKYLILWPG', 'BQCIMKOXTUIYCS', 'BQRQYDWAGUFNPM', 'BQUGPCWRPKTUKX', 'BRNIZHACPQWFSZ', 'BRZYNMMJXWMOTB', 'BTCHFQIHJNBAIA', 'BTCWAMWUOKZZSD', 'BTEUCACCHBACAM', 'BUMWNQYNSFZLKF', 'BUYUAIDNIVJKQS', 'BVTCVZFKKWAXPL', 'BWAKHACJSRIHQO', 'BXIBMFXITQUCHS', 'BYNZPKXNVQZKIW', 'BYTPYKJQCODQSM', 'BYYIKEXGMVNQER', 'BZTDCXHSIZQEGV', 'CAFCSCDPIOSFTK', 'CAPHCLSSGHDQDB', 'CAPYMPSPBONSIK', 'CBXRBSZHYOLIBR', 'CCMSFYQLAARTAV', 'CDCNNWOKFJJSEC', 'CDRAUTFEAMIHOP', 'CEBQKXMQMHBNEG', 'CERXCBGGJUQJCS', 'CFJHPMYDOYUUEC', 'CIESUIUFQBOWKF', 'CIRRPLBKKQDKLC', 'CJCOWXPEHPNZNU', 'CJFUMPWZVIVTHM', 'CKAYLZBYPYHISU', 'CKRGXIQABWCKAO', 'CLRDZLDOPKKMIW', 'CLSGMMWQPZDPHJ', 'CMWZMBWOVXQDBF', 'CMYAEWWMHJXXHY', 'CNAISMBUNYKCTP', 'CNBSZBNMYNOAFE', 'CNBYEZPLDTZWAX', 'CNCHCLORHOJJJX', 'CNFLHXRRTNMXKU', 'CNJHPFBKMFXLHQ', 'CNMDSXLRHPBVNB', 'CNUMSWIHQSORIU', 'CNUTXEWRVSMBSI', 'COIGNZPNFSHBLS', 'CPJNVZREEWTPHP', 'CQRVTJFXERJGIS', 'CQTJMQPJGBILRO', 'CQTXQQWHSQWIHP', 'CRMKLEGBLSSRBT', 'CRTVGEVFALXYDS', 'CSFAMZXLZFXFPJ', 'CSGIDKXLRFPOBV', 'CSHCXOALUXZRIY', 'CTBAKNXZXCEFNR', 'CTDXYILJUSWHMA', 'CTGXMUKXZTZUKY', 'CTNYRFVWDLKUSY', 'CTVBVTXKYXJBPE', 'CUONQARPWCJDGN', 'CVDSADHSBSLLEN', 'CVTURTUTDBLCPV', 'CWBNKVHAZSTOBJ', 'CWJLRIQBTYCEHT', 'CWMBLLRUDKVLPO', 'CWQWMXQBBLNBDN', 'CXOUZERKRKFIJP', 'CXSDALROFPBOGD', 'CYOSJSJMCVYUGZ', 'CYZHZDYXOFYMEZ', 'CZDCLXJHQIRPBD', 'CZPFLWBMDQACDT', 'DADMAIDELSPVAH', 'DANMXACZNMQALG', 'DAYBPBBJIXTJTN', 'DCAOKODYQBXDPP', 'DDEBQJGUOXHCEG', 'DDGCERFUIXLJEM', 'DDGPAHNECPPPET', 'DDLIPVZBUBEINY', 'DDSPRMFCHDKONF', 'DEZJITXQPWQQIE', 'DFILEJKYGSTVTF', 'DGAGOVDTOCHIHC', 'DGKKYAQPNNNOTO', 'DKCKSTQKXSZOMO', 'DKDAGSLYZJMDNC', 'DKERVYKQJIWGMD', 'DLGRFZNYZVUWIF', 'DLPSIWBPECAFMI', 'DLZKYGGTIZYVTN', 'DMDQTOKFEFJRTC', 'DNBIFZZWYKCDBR', 'DNCSKGQBOUTZLJ', 'DPTDFBVRSKNVOH', 'DQZOHMPAEPCFRF', 'DRGDJEYYHBFASZ', 'DRRUPNJHOOJVTL', 'DSZZBFFAWPXSCO', 'DUIISRXMDPITBB', 'DUPIUVDXCFVYQN', 'DUVAGEKGKNRFGH', 'DVLJLDBENWBINK', 'DVSQSSZFQPWTSD', 'DWVLRWPLSFMGPT', 'DXBMEWORLAINET', 'DXFVFBOFYLENIH', 'DXFYATJTZMXSSO', 'DXLNSUVSEQAXOG', 'DYBBXGOCTHYWFY', 'DZBCAQMMHHMJEB', 'DZJICANSANPAFH', 'FAGNTTOCGTZHQP', 'FAWLBDANSKFNKA', 'FBJOUSKTHCJJDL', 'FBYJTSNCBCXNOK', 'FCJMRUMHCHALKX', 'FCLHSSZLSQAREE', 'FCPUMXJSKQCOHW', 'FCRMOGAFFKBCHU', 'FCUOGGRRYJRKAI', 'FDGBSDJWCHDGEL', 'FDMPEKJCYVJLIU', 'FDSFWEHYLAUGCZ', 'FDVBMGJKUFXJGI', 'FEEHUQSWBRTCPF', 'FEGZSSLCPCPEIB', 'FELJWSTXVBTRJN', 'FEYUMZQMMKKCOR', 'FFHHOEROAYTVGE', 'FGLMGIWTWGDCSU', 'FGVAGIJFPHJVFO', 'FHBGMAPNQKMSTP', 'FHNGLPRPBDXNPQ', 'FHRMYFAIGBSXQK', 'FIFQBZNSEMSFSJ', 'FISDUVXBTLFBQM', 'FITPQINGXJEHCH', 'FJLVCLLRILIBDX', 'FJVWREVOEHRTQC', 'FKVGNFURVXNJTF', 'FMVUQNWJSMBWAI', 'FNQNPBITLISIPN', 'FNQUYASSUICNSC', 'FOEJUXILOQWVSE', 'FOGDWPJSSYRMQT', 'FOTCSPOUPISYMN', 'FOZIVSCOJODVGF', 'FPOIXWHPJVVSPO', 'FQVKVEOQEFTUMH', 'FQXQGNWXTQEISK', 'FQYKFRRYRVXANH', 'FRFUOSKJBLIGOX', 'FRSGJOXREOPAOM', 'FSTVXPBZADEMTQ', 'FSUZJLHLKOQCCE', 'FTJKYYIKZAGYNG', 'FTJSOQASZOBSIX', 'FTVLALNOPSWOJU', 'FUCWLEDWOIODRZ', 'FUQGTCHMNVDCLI', 'FUTRWUIVOHBWBX', 'FUXCQQHCSUAFEA', 'FVBLLZJZIYVFTJ', 'FWERSISDZUAILF', 'FWMBAVURSYZPQQ', 'FWXGJMMVHHGNLT', 'FXBOEULKOMCLPR', 'FXNKPYYGUHIJPK', 'FXXUBVJKIVVEBB', 'FYVULJUFWJJCSZ', 'FZRFPCMELNSKJL', 'GAAFCVPJHCTYQJ', 'GAXQAVCFBVQECV', 'GCNXFFICMQWBEB', 'GEFGHWTZOUCKBN', 'GEODGACZWAKDNG', 'GEYLMBAWINVHSH', 'GFJUTKSSTRAPGM', 'GGPNZJYRFMWTED', 'GJRRUIAXFXUZQR', 'GKNYXNKQZPECJX', 'GKPSPKSCTHUJDN', 'GLDDHDDKYVZVLD', 'GLGUCPQOYPEVGF', 'GLHFTGMDHJKSGN', 'GMCHETGFZLBARV', 'GMFPHMJHOAESRI', 'GMMNGEHASLIYKQ', 'GMPGGXIIHGWZAM', 'GMXUZLWYQJYTSZ', 'GPEMKQQOQUNMEB', 'GQVIVLXZONAJRE', 'GSAIXAVGFGMFCC', 'GSIRMKYDNILFQH', 'GTJZMZFVHYAQPH', 'GTXZHFXGCDMVMC', 'GURBFAWIURIBAY', 'GVPCOGXDPJDAFA', 'GVTRFVVTPWOUHN', 'GVYOOFJHCXUVLK', 'GVYVCITTXMUTPU', 'GWXISHXPOWMDKK', 'GYOBWJOLNXEMFV', 'GYZYWSYWXQSWDR', 'GZDNOFVRMBFKKO', 'GZHJSBCKZSBDEN', 'GZLGEEBMXWKFCA', 'GZOSBOHQSJVXSU', 'HBELYOBYFYOHIC', 'HBVSOBNCNMJMNS', 'HBXZVEXSRSCDLG', 'HDAXPYNMQBQEKP', 'HEVJUENNFNJUSL', 'HGIXRAYLALQBTE', 'HGJRKIRJRVVLAW', 'HGRMBWVABMQOOS', 'HHIDEHWSOOUZHY', 'HHMFRQLBONFNMD', 'HIRGFDIYYRDMDR', 'HJQJPTFJXSWXBH', 'HLGHROUBPBAQAE', 'HLHWMQITJKUZBO', 'HMFKURYEYVHJHZ', 'HNDFKFCTQLIIBY', 'HNJFSHSYSGLRKV', 'HNYDIBANRDTYPH', 'HPCXGQLZSGOARR', 'HPNNXEZSOQZVJY', 'HPUKXJJDUXCGCP', 'HQYWCSSVYSQOCK', 'HRWYEEPGYZXKHF', 'HSEQXQUCJAKCNT', 'HTQQFQOIIGGLHE', 'HTVACUMSTXQMED', 'HUIMHJUGPIMQPZ', 'HUIQBUFEACXDOH', 'HUMOZCZZFWTRRZ', 'HVJNJHUXMIPNCD', 'HWCQLGJWSXXVAE', 'HWFSLDRSZFYIMQ', 'HYICQXWCNSRLEO', 'HYMWJDFSCAEVPJ', 'HYVBYBUSIGRNOL', 'HYZTZTLNIFAGCF', 'HZIVKCOKAPTZCF', 'HZPOGHCOWOFJGP', 'IAFBLYOSDGRSEU', 'IAJOTZAHXSSILL', 'IBZVPOCYXYWYKW', 'ICOOLGLFQJTNDQ', 'ICSBEFFGMPQACA', 'IDEGVVRPNHZAIA', 'IDHGRFCJVRVAAH', 'IDJSXWFWTMXWCM', 'IDRPECVFBPTCAD', 'IDVVIEJDXUYKGZ', 'IDXKZAOXUUEFRW', 'IEEWLQODUMLILG', 'IEHFCXXFCUZCRN', 'IFGQRTKVXOAPAO', 'IGKOKXWLCPHGPF', 'IGPAVNFAANVFKB', 'IGUNDGJUCAELSV', 'IGXUXSLNOGTNII', 'IHDGEFNSZCLTSX', 'IIMKNKVHYUSVTK', 'IJCHMMKWWKYZFE', 'IJIPKVBSJNNSAK', 'IJLLITIZNOPYGL', 'IJOBJBSWKYFGMW', 'IJVRPMFEHIHION', 'IKBJUULGOKWNIO', 'IKIKUSOHIPBCSP', 'IKRAEHFAMXWINE', 'IKUZLLKNCDSRTF', 'IKYOPIMVJZBPFJ', 'ILCKXQFCKDUJOB', 'ILNISYBYSMLXCP', 'ILXGKVOCCXZGAJ', 'INASYKTUUSVUPZ', 'INOXKMTWWQTZGE', 'INVKIHVRQLNKTK', 'INYOCBUTTDDVOC', 'IOAROHGXJSVPCV', 'IOWURRYTMQPUJV', 'IQPYGYPSXHJCER', 'IRFPIMHIFZDGJP', 'ISAGUPGIYABCGK', 'ISGPWZKRZUSOTG', 'ISOBHJFYRHQCBX', 'ISXJNXZXNYGYEO', 'ITRBNPPOBCPGRW', 'ITURKQJVEIIOMH', 'IUXOCCCSSCCDQB', 'IVHZNXJKDOEYRF', 'IVTMNMHDNPEHFI', 'IWEFYGJRVUFIJO', 'IXISRCMTPDUGPV', 'IXOIAGCJUKIBED', 'IXUGFSJBPYFUIX', 'IXWVZHBKXDQBCK', 'IYFVVQKEGHNBAC', 'IZWFCYWDHZCMRB', 'JAHIGKNQMYKLGT', 'JAZPQKOTGZBLBX', 'JBOBWYIDGBSBOC', 'JBTYMMVXQSNBEU', 'JBVCTEXPWNSMRH', 'JCTXYZQXFKSAHG', 'JEHCKXMYDQVNAC', 'JFFJABZHHTUESS', 'JFPHXMUPDSEWMK', 'JHNMEGKYMBARFY', 'JJNWMUDJEBPGGA', 'JJYUGTWBQRYSTQ', 'JKIQAAXWTGINBS', 'JKNKWOBVFZBWGI', 'JLGIEVWKTIDYMA', 'JLVZHOCNNNMZET', 'JMXPLWGNNJRBEC', 'JOBUFKSUNUFCHM', 'JODXLZKLKOQUTK', 'JPDMNOUNSXMVBV', 'JPOYLYBDPVEMLR', 'JPQFPVZXONKUPM', 'JQLBJFGAUWYQJK', 'JQOZNGFBHDQMGW', 'JSJQDTDFFWFEOE', 'JTNCLMPAICKVFO', 'JTPPWIAFIXCFBD', 'JTYMSXFPXCGYQT', 'JUKHBGGTPYEKAV', 'JVUFYTDHZOKQDM', 'JWNAHWOZSSRXTL', 'JXDFAGABGALTRF', 'JXENJFRJGHZADK', 'JXMVWPRKTRTLOG', 'JXPIOORIDIFSJI', 'JYJDMGOWQKKZLL', 'JYUZREUZNJOFHC', 'JYXREXTYYPOUDU', 'KAAKCITYZKTPNP', 'KAKMKWQTHOOQFW', 'KAQCUYYDVPJNGC', 'KBHJLAKPAHRYEY', 'KBNUUXWLLNQTHP', 'KBOAESWKQIENAR', 'KBVLXZKFAYTHLR', 'KCSJFYYHKCIYKP', 'KDHYMTCWZCVWRA', 'KDNFEJUNHSNEAY', 'KDOBKQSVUKZVOT', 'KELGXAWNORBBIA', 'KEYFHKKDNZWYOG', 'KFGWTCXZPFFQJF', 'KFIJYJQICNJODT', 'KFOZRJWKMXUWAU', 'KIIAILNPUFOJDZ', 'KIKXUQVFWPGVIJ', 'KIRJJAMCKVZODE', 'KIYVAVKUYIZYRB', 'KJHCKKVWVWSYSY', 'KJKRCNXASOSSDI', 'KJOMCIVMLONZRB', 'KJQRYBNMLYSZTI', 'KKLHZHMZVQHUET', 'KLFSPNCRQABFGU', 'KMOZKIIXRSDZBD', 'KOCHHGSXLPQUNN', 'KOJOAACMQDYLSB', 'KONRAIOSWFYGAB', 'KPULLBDIGSBVKN', 'KQFMAPTUCIUYLL', 'KQHYLTVBPMXWNP', 'KRBBANXUQYPLKX', 'KRMJKBBEUJKREX', 'KRQZYHVVDHRBNO', 'KTHZYBXSTHEORL', 'KTUKLLBZPLOKKY', 'KUTNWMFFFWIVGC', 'KWBBSLULJVECCY', 'KWSNXJFXKWHLPQ', 'KWSWNSOJJHFMTR', 'KYRLYCHVOPHITP', 'KZLOBAZQVMCMGJ', 'LAALFGFPERPWQA', 'LAJMYAGJBBGHES', 'LAQYWZPKGQYFDZ', 'LARXCOCWWPDYRM', 'LAYQUTOPKVJNOT', 'LCOUFAQXKIGSNE', 'LDAXEBQHNPYSIT', 'LDFIALLZUSVQEH', 'LDUMVPRNJCGAFO', 'LEAWONVBVZIHGU', 'LEMHJTUKGOSUIX', 'LEQXYSQVUOUQOR', 'LFNKBTRMVHOQHH', 'LFVFELKILYEAEK', 'LGRKKCLNKJMDJC', 'LHQGKKLNKYMKLD', 'LKHCCGHUKRDMQH', 'LKUBARUJPBXSNP', 'LKWWAZVIICIDCT', 'LLLFBKOVPSFEKL', 'LLSVHLKJVSTBGP', 'LMQDNIMEXRMXQS', 'LNSCJRHAJQRNAP', 'LNVDAZINROAWDV', 'LOCMTPRZPXOYIG', 'LOKZMAJFLMVWQM', 'LOWUINBFUANGMA', 'LPFPQWRISQZGKF', 'LPZXSBJSRIGWTQ', 'LSDYDYWENAPFLF', 'LSMQEWSLGCFDQI', 'LSMXRFRPTGYKPP', 'LSPOEQPYTCLGSL', 'LSVPWOXFSGTWQV', 'LSZRUQFZFOOLCG', 'LTCUGAZLFMUJPV', 'LTRDRXYJADETJR', 'LTSDZWAOMJNDCC', 'LUNQCQKLGSRDEB', 'LVJNFSWKABVTAM', 'LWGAPNGUQLZTDX', 'LWKVTGOICWAQNI', 'LXTYHUIKONKXOX', 'LXYIGOWLNMDTGQ', 'LYROSHBDHPDOSL', 'LZGPDLHRPJRKNY', 'MANMLEMNNPKGGR', 'MAVLOFJNLFTDRH', 'MAVWEXCLUQDMTG', 'MAYGGWCUSOCFNT', 'MBCXHDCGGHSCOW', 'MBYJNDGZUHRNPU', 'MBZOQNPSIOFEEB', 'MDDXEDPPCCNEOR', 'MDPABYUMCWHGEG', 'MDRQARLBVCKWAV', 'MFABSMSCHRBBCG', 'MFSPTANGYOHWMU', 'MGMCZGSDDVQDFG', 'MHZIHWKIAZKSEJ', 'MIKUDEUHHBVNCF', 'MIMKKEIOAQJEDW', 'MJBOTESIVVQSOU', 'MJFUQXXACJGZOA', 'MJKVJQMGXYCJBH', 'MJPLNAZYMPOSSZ', 'MKEAIGUZVILTSM', 'MKXUNXOROGKXGR', 'MLCWWTKLNJSFAS', 'MLFWUZDCHCEULN', 'MLRBCGBWHOYDLB', 'MMFMLPRKQFOFBC', 'MMLOJPRGJKLENV', 'MNUKUCQNTRGACL', 'MOEHAQWZOZHKHX', 'MOWWGAXGUHGTKH', 'MQPBUPVELVBFHP', 'MQPDUYWMQYLWKI', 'MRLOHOWPEOYAHJ', 'MRNPMXVXLHUAAZ', 'MTCXAGXGJLMCHS', 'MTLNOOHCDPVTKF', 'MTOBRYJSEPYIEB', 'MUDVEGJEEGPWCM', 'MUNAYOVHTSHOLS', 'MUYDDDCQTZZOTE', 'MUZJNUCCRAFQTJ', 'MVHMXBXAFYBPHY', 'MWJCCUVAOZVCBL', 'MWKUHJLBRPRWLT', 'MWOYVJPGTNAVCC', 'MXSVVAATWINXNV', 'MXXDIVIZDPBCFN', 'MYANUUQAHJVCIJ', 'MYYYFESQMDWWTC', 'MZTBXZRGNULDMT', 'NAFFLBCJFVAQRA', 'NAGZVKHNOMIUJY', 'NARQOBNVRSAZCY', 'NBDBBKZCKQAUMD', 'NBTZCKQNPVKMMA', 'NCEGXONJJQIVNX', 'NCMPIYLCHOADOU', 'NDNMRAUGLWYCML', 'NEAXDBMLMJREMX', 'NFKAWMRCPFLQDS', 'NFSPISFISITVCT', 'NFXXCNWOYRJXRP', 'NFYCKXVAVSWMMR', 'NGCUOGGGWYYSIP', 'NGJDEPCIGMCLHI', 'NGKNGNWVHBGKAL', 'NGSQWGNVDGOWEV', 'NHLVDUNDDXDOHW', 'NHZHGGZGFIMYPN', 'NIOIWHRYPZIFPA', 'NITOXYYYKXCXLM', 'NIXXHTBKJFDUJU', 'NJWSTKFVBPQHJU', 'NJYCZSXALFACQO', 'NKLYPRBQUOKNRI', 'NKYHFEAPKQIHOF', 'NLRDGIGAJSRIHC', 'NMDUHVGTVSPWCA', 'NOEOXAXERQOUJL', 'NOGBPEQPPNVATM', 'NOKDMDUQNOOQQH', 'NOLJXENBOYEUIX', 'NOSCLSWAGPYSNA', 'NOXAGVQVIQEWEE', 'NPIWZDSRRLUCDY', 'NQDZDMRWHZNOPT', 'NQRXIPWYHUIILV', 'NQTHODUJAXKKAW', 'NRLDKOVNAZADRO', 'NRLHSXBFTVVTHQ', 'NRMQYECIASCFOF', 'NRNDNSNRSXMRPC', 'NSAIQZLRNVZNEY', 'NSLCIWJPJQGXBP', 'NTBINPRVGDZRDB', 'NUDXBCKZPUUWDZ', 'NUJYQWQEEOZJJA', 'NUKCZEJUOWARTH', 'NUUGSPBVCZHISY', 'NWMQTWDQCJDLAK', 'NXPPGXQXVCXYCA', 'NYFFDJMCDUJKEM', 'NYJUHUVBNBAGFY', 'NYOGOMLXCQLEQR', 'NYXWIFHFYIMBHW', 'NYYLVRXWCDEUKC', 'OAIHGRVSRLCIIF', 'OAZQJCOMAXQJNK', 'OBEPSWXOWLSKEM', 'OCAKYVCJKYRLPT', 'OCUJYKCNUPTBED', 'ODAIVRJEKZKXOR', 'ODGFFZQSAXCMHU', 'ODGNPKCLXGJSFN', 'OEABMBMQLSFMEF', 'OEDYXCNSIGVOGJ', 'OEKWKVFRNNVBKQ', 'OEZXCWCJDFPMFM', 'OFORELWDWCQDJE', 'OFXCKLGZPMIQSW', 'OGAXALANOUSIQJ', 'OHBCEYQNMLXKFL', 'OHKNYIONTDTKPF', 'OHKQJNBRVLKAPM', 'OHXABUZTKDRJQW', 'OJCKLQDABQACOA', 'OJEBEOUMNSCUBX', 'OJKMVBQBWPGYKH', 'OJNRDQITNWXHES', 'OKARFMWLCURGHY', 'OKJMABCYYFREQV', 'OKWUIKFKTSEYPW', 'OKZQUWJVHSFPMI', 'OLHVSNHHZBMVTF', 'OMFFFNKPYCMMCO', 'OMNFIVGZYGXEFU', 'OMORSVXKBWHAEV', 'OMRPEXJRTVYGAA', 'OMSXAJOLRMWKRS', 'ONRIQFUMPHOVPT', 'OOSMWJKWSYGEAF', 'OOSRMRDILVAUFD', 'OOXNKOMWIBSABS', 'OPSJXFKFWJCWOL', 'OQXOLJHSENHFOV', 'ORPYQDIRQQFHMN', 'ORXGHNYOLHZFJV', 'ORZKBSNSJZGOLV', 'OTBVCPAMHOOWJM', 'OUBMSFTUGXIKJN', 'OVCMDLZHBZSVKW', 'OVHDKMOAISTKKI', 'OWNJZGWFJZCXHT', 'OWQVYMWIQRYLQN', 'OXSKXXPRYXAVKJ', 'OYVIYFMNZDORKS', 'OZAPKOOSYRULMY', 'OZCWKEUZRRQKBE', 'OZNGPPZJHSPQQJ', 'OZQMPJQFPBMARJ', 'PAIPTPNQWCTCGW', 'PCJPCTTXZZCYNJ', 'PCWDDVWIOKRGMY', 'PCZNATIGHNBCPZ', 'PDURVFKREASOGK', 'PDWOVGGOJOSLFP', 'PEGCCPMKIGEPGM', 'PFLGGFYLFWBZEV', 'PFNVEWNWAIYGSN', 'PGKQROLWGUAMKT', 'PHBMBEWZYSUOET', 'PHKOHLBUMJDTID', 'PHNZXFPMUSKBGN', 'PHOFPUZHJRTBPL', 'PHQVTFZFEUFNEH', 'PHQZKZPAOGYCQD', 'PIBKMMWUBGQPOE', 'PIXNBTZYHUZQPB', 'PJICVUHPHWKPAP', 'PKOURRVPISXAMB', 'PKPFTMQXMZSAEM', 'PLUIIHOFLZEHRL', 'PMHXFIZDKBPGGY', 'PMMXTVQOPKIMNQ', 'PMQIHXRTCQEOIO', 'PMZGJHFOPSCHDV', 'PNGMWBXGXBWRTL', 'PNQZQYAXFXSMTL', 'PQUDURWEFHKENL', 'PQYQCKYBJRRFTJ', 'PRGBTZQXHBRSSC', 'PSLFFTIAVHLSOP', 'PTCVSQXMIDKWDI', 'PUAVPBMGXFTETL', 'PUDDBNNKNROIAP', 'PUOSMSSQMGSHNZ', 'PUXJIDSCMKFWGQ', 'PUXKDEAGIJHCSG', 'PYLKIUPCXXZTGX', 'PYPZOOUYIVNYLO', 'QADYSWVPQZHPJX', 'QAPOBXZKYIDNSE', 'QAZDBQHDJDPVJZ', 'QCELJMNQXLBNEB', 'QCGPIAOTRHHLDA', 'QCINFEXBNZPVAU', 'QDHHKNHTARQHOK', 'QDWMYFAAPGANII', 'QECOFOXMSUOKPB', 'QEJMZEVWBNIHNQ', 'QGDHQSSLFCOPRT', 'QGVJUSUOXGTYNO', 'QGXPDEPULAKYLJ', 'QHEBYNVJQWSAMH', 'QHMCAWYUOUMMOD', 'QHTYGINVHBAENL', 'QIFJNSSCVCWDNA', 'QJHRRNHSPKUUPS', 'QJOJKMLMCORERM', 'QJOVKFBIYRUDRT', 'QJYODWDWLCSUQW', 'QKEXYMVEUSDHTQ', 'QKPOKMRVZIKJSU', 'QKQIQCOLGJMGMZ', 'QLBHQICWTSTMCV', 'QLHSZODQECPPCU', 'QMGHBMDTZWEIAH', 'QMQKBCFTFCURHS', 'QMRMOABNESUARF', 'QNDGYPLCGUUYTL', 'QPAZOYKIFQFRGO', 'QPKNXIBMCLXUKX', 'QPLKNOYZXKPPGL', 'QQDGBTRAHYIRHU', 'QQLPWNCRLKHJNF', 'QQSLJGMVOKZLAU', 'QQUBCAWAIQXDSQ', 'QQXYTAGBPUNJMO', 'QRCGHPXOBINNGJ', 'QRIGVLRTKXADSO', 'QRINUMLUAANPMO', 'QROHNVUAILGMLO', 'QRPIHWRSWYFUHJ', 'QRSMVGDNHSWGOU', 'QSCPVHDQOPMWJS', 'QSXMCWNEUMDCIY', 'QTLPLQXYZYCRKT', 'QTLUKRQCHPEODC', 'QUNJYTBMMYDTLY', 'QUUJZHQUUVNXOQ', 'QVGLJBKTTNDAAP', 'QVHWICNBHLVFAK', 'QXPDCAIHWBUQQB', 'QXTGRTSQGNBIBQ', 'QXUVQIPBULZJCH', 'QYDYPEDNHZQUHS', 'RAPPDOHCZFEHMR', 'RBOVJHHEGYWUIT', 'RBOZLZRJSUMPHN', 'RCZNRZRLTRUKOZ', 'RDWLCBPGEYREOZ', 'REEBPNIXIMJJLA', 'REMXSRAIGVHFFZ', 'RENOVJFFNXVMRA', 'RERXUANSIVWPPM', 'RESLBUQWFFAHOO', 'RFAGMSJASAADPI', 'RGOSTRZTMDQGNW', 'RHHYDKYTVMWEBI', 'RKMIIEDWJMOAAO', 'RKUVVFFRTIZZPZ', 'RLCQJSDEQVXYCH', 'RLJLKHFHYBZLCN', 'RLUSASLNAIBMLB', 'RMDTUNBEUZTGES', 'RNAPRQVOCWUMTD', 'ROJBNJADQQPROT', 'RPCYQPPBUQCSCB', 'RPGNOJOGOPYQKN', 'RQCCEUUBOOEXPI', 'RQTBOWRMJMKQTR', 'RSIGRRRGGQUURV', 'RSLZKEDCBSOFSQ', 'RSPRDQSPTKZSSL', 'RSRVHNHSWOIDCU', 'RSVSCEUVMOSUQD', 'RSWHLMTYLRNNJP', 'RSYHIQFVTOIRRJ', 'RTDHHBCZWYTGKK', 'RTKCCBCUTAQRDO', 'RTWBIMLSFFLMHK', 'RUUKPGBBTISMOW', 'RUYALUNOUBFLAS', 'RVBGOGMIHUYSGY', 'RVEVEERVRUBADT', 'RVGDOSIDIVZORW', 'RWGZDABKGVXRLP', 'RXVLWOASLILNTF', 'RYBIIRYBJFOQQU', 'RYWLNMOCLKMYHL', 'RZHLFONOSSNLKU', 'SBKGNLJKEBOOIE', 'SBOGXXBFSHVTPA', 'SCHJIRQSHUKWIH', 'SCWFQVPQNOYALU', 'SEFGJTTXBRMCFG', 'SGADZWYWXRQMFV', 'SGBLDMTZYODKAS', 'SGDVMWZPHCOPIA', 'SGECASOYHJNCNT', 'SGJCXGUDNGRQOR', 'SGVUTKYFKJDPQZ', 'SGZGBGCDBQUGDY', 'SHHGSFYJIIZIPW', 'SHVBKKBPFKAXAM', 'SHXRLUDBNNJGRL', 'SIYSLYZODBECGI', 'SJOITMBJIDECBL', 'SKBXYAQDOZLMBB', 'SKZVQJBCOKAWND', 'SLCCXSLSRSRAKU', 'SLGYIJISOJEHIS', 'SLPWVUOLLZPSMC', 'SMJILDGSWBWXJL', 'SNDZXJXOEXLSTJ', 'SOFKJFGVPCTCNI', 'SOFYHIMDQXYHPR', 'SOHDEBRYKCUTBX', 'SOLNFBGGOSKZMB', 'SPGVZAVBLDVYAO', 'SPHNQZAYIAKCQM', 'SQLPOWDNTDSSND', 'SQXBFRFABWYXTK', 'SQXFFRLGWMSHIQ', 'SRDKHIIUQFQTHK', 'SREAXUGGKSHHRB', 'SRJNWBCVEGGWHE', 'SSGNNPWCHIRRMS', 'SSIZDCFTVDJRMC', 'STBQITBJRUBSGB', 'STFOWUONFFNDAK', 'STRLHXMOSHSUMU', 'SULUSXOPCDPBPR', 'SVDBIGIVHVFLKB', 'SWGCLBDERQBHFV', 'SXFZNNFTUDCYDC', 'SZEIHLWKTQZRDG', 'SZFCDAKAHKCSFP', 'SZMGCGMODIEDBW', 'SZPCQWQOQRGTEC', 'SZRCABIDVOLUTD', 'SZSGOFGKGURSCF', 'TUHJXHMIMRGXNK', 'TVFUNQVNPMJEJN', 'TVOLMGNADHTWPG', 'TWASFPNAPYBWGQ', 'TWFMYOVKZIHMKE', 'TXNYEBQLTSPFJZ', 'TYECPOWZCIAJJH', 'TYKQOOCAHIPJAI', 'TZRWDWKXDUAVKB', 'UAHHPVBWJLIMHW', 'UAIUFDWNGCFQEB', 'UAMIIEASFMEXMW', 'UAVPXHCMVUXVRH', 'UBUKKHPYYJOZQQ', 'UBZIQTLNPOQANH', 'UCEFLUFDZAGDAL', 'UCGQCVGDUNIOOH', 'UCGVZWDTPSJZCX', 'UCHVDWMFIHVVCK', 'UCXPIYAAZSMCHX', 'UDBCWEDJIFRWGE', 'UDDMVFSHHRAGQK', 'UDJJWPYGVHKKGP', 'UDQFHQVJHLWWSN', 'UDQSILLLQSHCQO', 'UFUDVZVBJPXSTB', 'UFYAAVJBFMKDIN', 'UGCMPJQYXSKEHJ', 'UGKXNQOPZKTUHB', 'UGYBNRLZLXCAIM', 'UHMKQVBZGADJNQ', 'UHXVHEBIHUVWPK', 'UICQINUHHKVNLG', 'UINWRNKOCBDSGZ', 'UJJWXIBLJJYFLP', 'UJUDNGZTYMUXIU', 'UJWKXZIRPIILBR', 'UKEJRUFGZPQLNG', 'ULFHENAMWDEDKL', 'ULJHJYNNDQQYPO', 'ULJWTDBMKYWYMN', 'ULMATWCJOATXLK', 'ULQRPZOUQYSIAR', 'ULVPMHAWUIKBTQ', 'UMAMITLPHCRDFL', 'UMDZFZSIUMRISE', 'UMXKOGQJUFSVBA', 'UNWPPVYBBFNIKF', 'UOXFCUMITMUVOA', 'UQECRXKPHNTPRS', 'URJIOIKRXGNVQM', 'URTZEVUXVPFMTD', 'URUUXFHJHNGLSL', 'USFMRVXFQYBUQI', 'USVNRZFYVTYNND', 'UTDXFTYIDMNSLA', 'UTJPYRSBYTTYAI', 'UTKLLLAJOLVHQV', 'UTWNIAPTFMGNMA', 'UUBIZJMAJXVZPD', 'UUMWSMQJVYOVIO', 'UUSCXCYBXZHAJU', 'UUXUYGIQTFKFDK', 'UVJSVRXMJPVQNJ', 'UVMRLBWCOPJSAW', 'UWKWEUBLVLVLMU', 'UWKWEXARUAYLKQ', 'UYJMDBWWUCHGJV', 'UYNMOLJVYRUMPO', 'UYSDVIAEYXKAQI', 'UYVKDBGKZBUJPD', 'UZAUVXSGWJSQLQ', 'VAMKRULOSBEPFV', 'VAXAYEHVEZMMAW', 'VAZFLOQCUUKZBR', 'VBBNMTZAXVXFCE', 'VBMZNBWJUWJWSG', 'VCFKJIKMBFMOPW', 'VCWXFJVIEJBLBZ', 'VDNIEQFSLSKIGT', 'VDTYYNBIYDHPJU', 'VEMHQLLVQVSMQE', 'VEUOAZDKGYGPOI', 'VFJZYEUFIAEOTG', 'VGAILDIMZIADCJ', 'VGJMUWNJMBXZQJ', 'VGYOFGGZGMQCKM', 'VHKKGSGPBQVVAA', 'VJFLHMCUIACWDW', 'VJFNLTGSLFTRNZ', 'VJGBEQPMLBHFJU', 'VJNFOMPQZSQHBW', 'VJQYBXHNGFZYQL', 'VJRORXUNISCFNW', 'VKTGLWDOYLIZRR', 'VLJBRIJFLZTKFR', 'VMRPMBHMYXBXIA', 'VNKRWTKURUFIJA', 'VOAHOEFYWXCILL', 'VPDNUTJRSABBLL', 'VPWHFHRHTBYXDM', 'VQUWQTDTOQYIMT', 'VRIQVHBEUQDOSX', 'VSAGFMKRTLAXIK', 'VSILUGHFGOPLJV', 'VUTWXYKQKCVGMH', 'VUVNYKOHTNRXEQ', 'VUWFTZMXLXBKNC', 'VVEKBNZEXGAJGH', 'VVWZRZMLBOYLCB', 'VWFXURSKTSDKTC', 'VWMAUTAZSBAPNM', 'VWWJVYBSXVQIRS', 'VXOCPFKRHDNZEH', 'VXRPUSQBRRPJLA', 'VYBNXBFHGWBTAX', 'VYBPODOOTVRMRQ', 'VYCOVTJXDISOEU', 'VYRSDMYXIBQWTJ', 'VYVHFFNYAQPKRD', 'VZEDYKHLGYDUEL', 'WAMGAOHFLZXOPC', 'WAVJCEPIAJRNRI', 'WBDCSGQHOTVDGX', 'WBGBTJMWLCFWPX', 'WBXITJFMGLVEOJ', 'WCRUZHMHNOHXPH', 'WDHMRFKUJMGEAI', 'WDLISNZURWFKEI', 'WECAUYZWCORFPY', 'WECRDHAIJNGHKS', 'WGSKEMBSODWIKF', 'WHVPDDPSPKUMKP', 'WIDUVWYDXUKDMZ', 'WIXHSXUJBXCUJP', 'WJBXECQIHYYAKO', 'WJMNLFMWXMZTDU', 'WJUUOHJFDJFZCF', 'WKFVPVLZIMVPDX', 'WKUOXJUEHWYCLQ', 'WLFOHXHNVHVPKC', 'WLMNUGAWPNKUOC', 'WLOQZDPJYRHPBH', 'WMGJTAWMLLUYSO', 'WNCWPNQGGGCHRC', 'WOOQOGWASUYZNH', 'WPYNZZMIGZXKJR', 'WQBWHRXSNPJELQ', 'WQKRKQXQYYGBOM', 'WREUKWQYACBOEA', 'WRQKFPCOLGAHDI', 'WRUYSVOODWJQFL', 'WRWZGWOGOIMILK', 'WSBXPBNYPHBCNN', 'WSVWIRRDFZHVSI', 'WSZYYCDYIBESQD', 'WTUIZSCWSHAIEN', 'WUMWYMPFGZLSJB', 'WUUZNSFKJPMQCR', 'WUXSPUVQSRFJGX', 'WVJUKDURDYIMJB', 'WWAHAGGDXNYRAM', 'WWCOMPJXHYFWOQ', 'WWEHTZRONYIFRZ', 'WXJCMWNAHMFFHT', 'WXYXJXVRMRNCGZ', 'WYFUMCDTAOFECE', 'WYHCYLMMVVMPQI', 'WYKXPACJUIUJRR', 'WZLGOXNIQRUYFJ', 'WZMHYVIDRXPCRS', 'WZYFEBBZOIRKCQ', 'XBKPHUXVIMPYHA', 'XCDNBPHJHGZZFS', 'XCEORCONEHMNPE', 'XCLLWRRTNRTNFY', 'XCQBVSNSGYCBHB', 'XDAIWYHPQONUFP', 'XDCZTYGFKYPRBH', 'XDUQNIKYRWYBBQ', 'XFHLOYCLMCTXAR', 'XGTGFAONFSFTQO', 'XGWWRMJULXMMGV', 'XHDUXXGTEIIBFO', 'XHUDNPXYTKJELP', 'XHVIXHZVUYUHBU', 'XHZBRHHPRRPZOK', 'XIBPAEJNXQXJLB', 'XICCNYVCZCOHRZ', 'XIUWSUOMSGIZEG', 'XJERZBKVAXWPNA', 'XJYOZDBNQNLCFK', 'XKRPZIZGVVUXRF', 'XLWHBXOBDROAKK', 'XMLGLJQGXWYYFE', 'XNJGGORLKPSHEM', 'XNLWWTGAADLNQX', 'XNOIDOSEOHLQMI', 'XNQSUZDTPAQFBJ', 'XNRUZXGMJCDIMO', 'XNTQURXGIMAODM', 'XPDLGEQANAWTIS', 'XPPWJDZAOPZIMR', 'XPXSJXLCUIIUHO', 'XPZHNZCMUVGUSJ', 'XQTYFHLKAUJCME', 'XRLCEEMJMHCFOU', 'XRPSCGSCWKLADY', 'XRVHSRDYGXZUAL', 'XSEYBVMJOAJSQZ', 'XTVQJWZVNNSCLH', 'XTYKEPSOSMIEJB', 'XUNJDWFBBOTJKL', 'XVPXAZKBKCVCLA', 'XWHIYWNQNOBFQC', 'XWHPDEFRERGICM', 'XWSXQEPMLHHNST', 'XWXYNPSFFGWJCY', 'XXFYNNHTZTUGCS', 'XXNLGFCPHVOELT', 'XXVJKMVWLOAKJJ', 'XXZZKZLGUKHGPT', 'XYQACUIGKVYVPS', 'XZPDIYOHLNGEIU', 'XZTAXSUDRUYLKG', 'YABKYKCRJCWSGX', 'YAFHHTIHPIMPKP', 'YAOOANXVMTYYKP', 'YBIRMWVBYZVQTL', 'YBJGDSYKIPMRIY', 'YBRVKGSUHFCMRG', 'YCIMNIILFXJIGH', 'YCTXJXMYZHQJAO', 'YCZADYYNPXGUMN', 'YDGNZQSAOYJEFG', 'YFICZPRIPSSFMY', 'YFLBDRISBGGBTE', 'YFPYRDHNGRAGAD', 'YFYDEIFZCSGXRC', 'YGZOFMXZRLCSCP', 'YHGARHFBHBQFRH', 'YHLQQEOXAWYGJR', 'YHSCYCLAFNYBNQ', 'YHSOUNWALQDYMI', 'YHVNDFUCGKXHTA', 'YKDFFNKHIMVRIC', 'YKEWHBRZANMCKD', 'YKUKQVZMZDWADQ', 'YLODLNFXLYCBLK', 'YMLANHRQYUEHQP', 'YMYAWILNGGXNDU', 'YMZABCBNHRNPIO', 'YNHKAHQVOJLBSC', 'YNIHSUMJYNQQDG', 'YNOPAOGXJHFKLP', 'YOADJBZELNKETG', 'YOEKOLMZFJXACJ', 'YPEHDHOGJIKHRP', 'YQBVXDVPWNRVSH', 'YQERKIUHFLUKDY', 'YRGOYVFPYBBRIV', 'YRJYWCFBNOQNBQ', 'YSKNGGUJJXOGPW', 'YSXKQFAJLIQBQX', 'YTMPBURVWMIUTL', 'YVMSSRXNDFUWLG', 'YVTCGMDVKBTZBB', 'YWDDUVAQEVZDJT', 'YWORWKJZTBRJRT', 'YWXFUKGEXDPPIR', 'YXPYAFLLIRAEKD', 'YZQZAKPYFRSULO', 'ZAQDXHKDGVOESI', 'ZAUZIDNCMBNFEC', 'ZBBYVCPQYFCLDQ', 'ZBEOUDJSOXZBCV', 'ZBFQGCLMIITTOT', 'ZBORUKLVUKYGSN', 'ZCKFLKUPCDIMGW', 'ZDYVCYTWTFPEGO', 'ZEDUQEFPRWHXAB', 'ZETFXUNMLXZIHV', 'ZHFOYEBXHJXADG', 'ZHJUBZITWHMULB', 'ZHNTUSLZHIKDBL', 'ZHONDAFBXUOSMJ', 'ZIHGQOKNIICASS', 'ZIOXKGCKWVPVQY', 'ZIQDXYCIGLWXFG', 'ZIXVEXYZSDXNHF', 'ZJEVYGXEFWVBGN', 'ZJMJHSUMOAALAO', 'ZKGOFARPPGXWIF', 'ZKIJAKHUYJQTES', 'ZLLHVBYBJFDHOS', 'ZLWLZQHVLCRWIV', 'ZLZJTMCPNGOOMO', 'ZMFPBSURHJACSD', 'ZMMPMTRDXYZDMO', 'ZMYUATZWPQISTH', 'ZNBKTBODTDGFHD', 'ZNWJDMZUEDTZJK', 'ZOEOBONYNBSPRT', 'ZOOIKJVANJCVON', 'ZPARWVJITDQQPY', 'ZPBVWQGGKZIMAJ', 'ZPFMAWFCJKIGAS', 'ZPFZWRXLJGQBDC', 'ZQDOUMCFEGPSGZ', 'ZQEHJJZZEVXBPN', 'ZQMHDWTWTDCDKX', 'ZQMRMIRLOFCRHU', 'ZQNACOQJZOTSIQ', 'ZQQPKPGMNWXUQI', 'ZRAIBUQMKAZOBP', 'ZRXUYHXDBXXTMY', 'ZRYCPFFMFUHYGJ', 'ZSGUGEYHQIHLDX', 'ZSVUQDAEQGLDEL', 'ZTDMMUFSJABJGE', 'ZTLQEMFMRBFWOY', 'ZTVZFJITCKNWRS', 'ZUUWEFGYZUWZQI', 'ZUZZPPAJBKGYIV', 'ZVYHTFZVZAGZHP', 'ZWLXDAQJHJNMFR', 'ZXJLDLLCWXUFJM', 'ZYHCSUZNAZQITA', 'ZYKANGMCBCQZGW']
TARGET_REF = {}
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


# ---- expA195 PubChem mass-band arms (copied from expA182's probe_arms.py; only the arm list, the band mask and the
# truth_ppm diagnostic are new). One full-window pass 2 per molecule; every arm is a subset of the +-10 ppm window.
# (name, N1, calibrated, band): band = None keeps the whole window; band B keeps candidates with |ppm - (-1.5)| <= B,
# ppm = (exact mass - target) / target * 1e6, before the shortlist (so the 15,000 slots go to in-band structures).
MASS_CENTER = -1.5
ARMS = [('A0', 5000, False, None), ('A1', 15000, False, None), ('M45', 15000, False, 4.5), ('M3', 15000, False, 3.0)]
POP_LAM, POP_UNION, K = 0.15, 200, 25            # c078b-a cell 'POP_LAM, POP_UNION = 0.15, 200'
S_TAU, POP_TAU, REL_TH, REL_PROMO = 6.0, 5.0, 600.0, 150.0   # c078b-a gate constants


def init2(pc_dir, bits_path, pool_meta_path, code_dir, pop_dir, drop_path):
    init(pc_dir, bits_path, pool_meta_path, code_dir, pop_dir, drop_path)
    _W['pop_parts'] = []
    for name, f in (('sm', 'pc_src_mask.npy'), ('syn', 'pc_lsynonyms.npy')):
        p = os.path.join(pop_dir, f)
        if os.path.isfile(p):
            _W[name] = np.load(p, mmap_mode='r'); _W['pop_parts'].append(name)
    try:
        sys.path.insert(0, pop_dir)
        from aligned_public_priors import load_lotus_refs, lotus_log_prior
        _W['lotus'] = load_lotus_refs(pop_dir, tier_rows=len(_W['mass'])); _W['lotus_log'] = lotus_log_prior
        _W['pop_parts'].append('lotus')
    except Exception as e:
        _W['lotus_err'] = repr(e)[:200]


def _prod_pop(a0, n):
    """Production PubChem popularity (V17_PATCH): ls + lp + 0.5 src(bit 1) + 1.0 np + 0.5 lotus + 0.5 syn."""
    sl = slice(a0, a0 + n)
    ls_lp = np.asarray(_W['lsid'][sl], np.float32) + np.asarray(_W['lpmid'][sl], np.float32)
    pop = ls_lp.copy()
    if 'sm' in _W:
        pop += 0.5 * ((np.asarray(_W['sm'][sl]) & 1) != 0).astype(np.float32)
    pop += 1.0 * (np.asarray(_W['np'][sl]) != 0).astype(np.float32)
    if 'lotus' in _W:
        pop += 0.5 * np.asarray(_W['lotus_log'](np.asarray(_W['lotus'][sl])), np.float32)
    if 'syn' in _W:
        pop += 0.5 * np.asarray(_W['syn'][sl], np.float32)
    return ls_lp, pop


def probe(task):
    mid, target, z, truth_ik, truth_key = task
    t0 = time.time()
    chem, Chem, gen = _W['chem'], _W['Chem'], _W['ecfp4']
    tol = float(target) * 10.0 * 1e-6
    a0 = int(np.searchsorted(_W['mass'], float(target) - tol, 'left'))
    smis = _W['pc']._window(float(target))
    n = len(smis)
    g = dict(mid=mid, n_window=n, truth_in_window=False, pop_parts='+'.join(_W.get('pop_parts', [])))
    if n == 0:
        return g, [dict(mid=mid)]
    iks = np.asarray(_W['ik14'][a0:a0 + n]).astype('U14')
    tw = np.where(iks == truth_ik)[0]
    g['truth_in_window'] = bool(len(tw))
    raw_e = _W['raw_e']; z_e = z[_W['sel_e']].astype(np.float32)
    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)
    for i, s in enumerate(smis):
        m = Chem.MolFromSmiles(s)
        if m is None:
            continue
        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True
    part = E @ z_e
    part[~ok] = -np.inf
    del E
    nok = int(ok.sum())
    if nok == 0:
        return g, [dict(mid=mid)]
    pop_d, pop_p = _prod_pop(a0, n)

    pm = np.asarray(_W['mass'][a0:a0 + n], np.float64)
    dppm = np.abs((pm - float(target)) / float(target) * 1e6 - MASS_CENTER)
    if len(tw):
        g['truth_dppm'] = float(dppm[tw[0]])

    def shortlist(N1, popv, band=None):
        okb = ok if band is None else (ok & (dppm <= band))
        nb = int(okb.sum())
        if nb == 0:
            return np.zeros(0, np.int64)
        pb = np.where(okb, part, -np.inf)
        n1 = nb if N1 == 0 else min(N1, nb)
        s = np.argpartition(-pb, n1 - 1)[:n1] if n1 < nb else np.where(okb)[0]
        pp = np.where(okb, popv, -np.inf); ku = min(POP_UNION, nb)
        return np.union1d(s, np.argpartition(-pp, ku - 1)[:ku])

    g['par_in_short'] = bool(np.isin(tw, shortlist(5000, pop_d)).any())      # parity with the dump (ls + lp union)
    t1 = time.time()
    bits = _W['bits']
    fz_all = np.full(n, np.nan)
    for i in np.where(ok)[0]:                                                  # pass 2 over the whole window, once
        fp = chem.raw_fingerprint(smis[i])
        if fp is not None:
            fz_all[i] = float(fp[bits].astype(np.float32) @ z)
    g['secs_pass2'] = time.time() - t1
    if len(tw):
        fzr = fz_all[tw[0]]
        g['truth_part_rank'] = int((part > part[tw[0]]).sum()) + 1            # 1-based partial rank in the window
        g['truth_full_rank'] = int((fz_all > fzr).sum()) + 1 if np.isfinite(fzr) else -1
    keyc = {}

    def key(i):
        if i not in keyc:
            keyc[i] = chem.score_key(smis[i])
        return keyc[i]

    def arm(idx_s, stats):
        idx = idx_s[np.isfinite(fz_all[idx_s])]
        if not len(idx):
            return dict(n_short=0, rank=0, S=0.0, top_pop=0.0, fz_top=np.nan, mu=np.nan, sd=np.nan, top5='')
        fz = fz_all[idx]
        fz_top = np.nan
        for j in np.argsort(-fz, kind='stable'):
            k = key(idx[j])
            if k is not None and k not in _W['pool_keys']:
                fz_top = float(fz[j]); break
        mu, sd = (float(fz.mean()), float(fz.std())) if stats is None else stats
        sc = (fz - mu) / (sd + 1e-9) + POP_LAM * pop_p[idx]
        out, seen, rank = [], set(), 0
        for j in np.argsort(-sc, kind='stable'):
            i = idx[j]; k = key(i)
            if k is None or k in seen:
                continue
            seen.add(k)
            if k in _W['pool_keys']:
                continue
            out.append((k, float(sc[j]), float(pop_p[i])))
            if rank == 0 and (k == truth_key or iks[i] == truth_ik):
                rank = len(out)
            if len(out) >= K:
                break
        return dict(n_short=int(len(idx)), rank=rank, S=out[0][1] if out else 0.0, top_pop=out[0][2] if out else 0.0,
                    fz_top=fz_top, mu=mu, sd=sd, top5=';'.join(o[0] for o in out[:5]))

    res = {}
    for name, N1, cal, band in ARMS:
        res[name] = arm(shortlist(N1, pop_p, band), (res['A0']['mu'], res['A0']['sd']) if cal else None)
        for f, v in res[name].items():
            g[f'{name}_{f}'] = v
    g['n_keyed'] = len(keyc)
    g['secs'] = time.time() - t0
    return g, [dict(mid=mid)]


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
    h = split[(split.fold == 'hold') & (split.key.isin(nat) | (POPULATION in ('hold', 'hold180'))) & ~split.inchikey14.isin(excl)]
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
    if POPULATION == 'hold180':   # HOLD-180: structures whose every train spectrum is enveda-180 (no public library,
        non180 = set()            # so never in MassSpecGym and never seen by the forward models)
        for rg in range(pf.num_row_groups):
            t = pf.read_row_group(rg, columns=['inchikey14', 'ingest_lib'])
            t = t.filter(pc_.and_(pc_.is_in(t['inchikey14'], value_set=want),
                                  pc_.not_equal(t['ingest_lib'], 'enveda-180')))
            non180.update(t['inchikey14'].to_pylist())
        q = q[~q.inchikey14.isin(non180)]
        log('hold180: dropped structures with public-library spectra', len(non180))
    q = q[q.base_peak_intensity.isna() | (q.base_peak_intensity >= 1000)]
    q = q.sample(frac=1.0, random_state=CFG['SEED']).sort_values('inchikey14', kind='stable')
    q = q.groupby('inchikey14', group_keys=False).head(CFG['MAX_SPEC']).reset_index(drop=True)
    mols = list(q.groupby('inchikey14', sort=True))
    mols = [m for m in mols if m[0] in set(ONLY_IK14)]   # expA195 panel filter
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
        target = float(TARGET_REF.get(ik, np.median(nm)))   # as expA182 (H: own median)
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
    with mp.get_context(os.environ.get('PC_DUMP_MP', 'fork')).Pool(CFG['WORKERS'], initializer=init2,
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
        '| truth in shortlist', int(M.par_in_short.sum()) if len(M) else 0)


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
