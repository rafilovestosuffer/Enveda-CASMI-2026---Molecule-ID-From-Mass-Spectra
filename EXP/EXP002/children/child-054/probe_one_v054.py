_NPL_LAM = float(os.environ.get('CASMI_NPL_LAM', '0'))   # child-056: Ertl NP-likeness in the ORDERING score only


def _npl(smi):
    if 'npm' not in _W:
        import sys as _sys
        from rdkit.Chem import RDConfig
        _sys.path.append(os.path.join(RDConfig.RDContribDir, 'NP_Score'))
        import npscorer
        _W['npm'] = npscorer.readNPModel(); _W['nps'] = npscorer.scoreMol
    try:
        mol = _W['Chem'].MolFromSmiles(smi)
        return float(_W['nps'](mol, _W['npm'])) if mol is not None else float('nan')
    except Exception:
        return float('nan')


def probe_one(task):
    """child-054: task = (mid, target, z) -> exactly the v17 probe; task = (mid, target, z, zE) -> the same v17 probe on z
    for every gate quantity (fz_top, S, top_pop: unchanged), while the returned PubChem list is ordered by zE (FPNet A + B
    + DreamsFP-v2 logit mean) over the union of both pass-1 shortlists, with the same z-scoring + popularity score."""
    mid, target, z = task[:3]
    zE = task[3] if len(task) > 3 else None
    t0 = time.time()
    chem = _W['chem']; Chem = _W['Chem']; gen = _W['ecfp4']
    tol = float(target) * PPM * 1e-6
    a0 = int(np.searchsorted(_W['mass'], float(target) - tol, 'left'))
    smis = _window(float(target))
    n = len(smis)
    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0, fz_top=None)
    if n == 0:
        diag['secs'] = time.time() - t0
        return mid, [], [], [], diag
    raw_e = _W['raw_e']; z_e = z[_W['sel_e']].astype(np.float32)
    E = np.zeros((n, len(raw_e)), np.float32); ok = np.zeros(n, bool)
    for i, s in enumerate(smis):
        m = Chem.MolFromSmiles(s)
        if m is None:
            continue
        E[i] = gen.GetFingerprintAsNumPy(m)[raw_e]; ok[i] = True
    sc1 = E @ z_e
    sc1[~ok] = -np.inf
    n1 = min(PC_N1, int(ok.sum()))
    diag['n_pass1'] = n1
    if n1 == 0:
        diag['secs'] = time.time() - t0
        return mid, [], [], [], diag
    top1 = np.argpartition(-sc1, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]
    use_pop = ('ls' in _W) and _POP_LAM > 0
    pop = (np.asarray(_W['ls'][a0:a0 + n], np.float32) + np.asarray(_W['lp'][a0:a0 + n], np.float32)) if use_pop else np.zeros(n, np.float32)
    popu = None
    if use_pop and _POP_UNION > 0:
        pp = np.where(ok, pop, -np.inf); ku = min(_POP_UNION, int(ok.sum()))
        popu = np.argpartition(-pp, ku - 1)[:ku]
        top1 = np.union1d(top1, popu)
    allidx = top1
    if zE is not None:
        sc1E = E @ zE[_W['sel_e']].astype(np.float32)
        sc1E[~ok] = -np.inf
        top1E = np.argpartition(-sc1E, n1 - 1)[:n1] if n1 < n else np.where(ok)[0]
        if popu is not None:
            top1E = np.union1d(top1E, popu)
        allidx = np.union1d(top1, top1E)
    bits = _W['bits']
    fpc = {}
    for i in allidx:
        fp = chem.raw_fingerprint(smis[i])
        if fp is not None:
            fpc[int(i)] = fp[bits].astype(np.float32)
    fz, idx = [], []
    for i in top1:                                   # the v17 path, same iteration order -> identical gate values
        f = fpc.get(int(i))
        if f is None:
            continue
        fz.append(float(f @ z)); idx.append(int(i))
    diag['n_pass2'] = len(idx)
    if not idx:
        diag['secs'] = time.time() - t0
        return mid, [], [], [], diag
    fz = np.asarray(fz, np.float64); idx = np.asarray(idx)
    keyc = {}
    def key_of(i):
        if i not in keyc:
            keyc[i] = chem.score_key(smis[i]); diag['n_keyed'] += 1
        return keyc[i]
    for j in np.argsort(-fz, kind='stable'):        # gate quantity = v16's pc_fz[0] (best non-pool structure by raw f.z)
        k = key_of(int(idx[j]))
        if k is not None and k not in _W['pool_keys']:
            diag['fz_top'] = float(fz[j]); break

    def ranked(fzv, idv, npl_lam=0.0):
        zf = (fzv - fzv.mean()) / (fzv.std() + 1e-9)
        sc = zf + _POP_LAM * pop[idv]
        if npl_lam > 0:
            nv = np.asarray([_npl(smis[int(i)]) for i in idv], np.float64)
            nv = np.where(np.isfinite(nv), nv, np.nanmedian(nv) if np.isfinite(nv).any() else 0.0)
            sc = sc + npl_lam * nv
        out, out_s, out_k, out_p, seen, n_in_pool = [], [], [], [], set(), 0
        for j in np.argsort(-sc, kind='stable'):
            k = key_of(int(idv[j]))
            if k is None or k in seen:
                continue
            seen.add(k)
            if k in _W['pool_keys']:
                n_in_pool += 1
                continue
            out.append(smis[idv[j]]); out_s.append(float(sc[j])); out_k.append(k); out_p.append(float(pop[idv[j]]))
            if len(out) >= K:
                break
        return out, out_s, out_k, out_p, n_in_pool

    out, out_s, out_k, out_p, nip = ranked(fz, idx)
    diag['n_in_pool'] = nip
    diag['S'] = float(out_s[0]) if out_s else 0.0          # gate quantities from the v17 (z) path
    diag['top_pop'] = float(out_p[0]) if out_p else 0.0
    if zE is None and _NPL_LAM > 0:                          # child-056 alone: same set, NP-likeness in the order
        outN, out_sN, out_kN, _, _ = ranked(fz, idx, _NPL_LAM)
        diag['top1_changed'] = bool(out and outN and out_k[0] != out_kN[0])
        out, out_s, out_k = outN, out_sN, out_kN
    if zE is not None:
        idE = np.asarray([int(i) for i in allidx if int(i) in fpc])
        fzE = np.asarray([float(fpc[int(i)] @ zE) for i in idE], np.float64)
        outE, out_sE, out_kE, out_pE, _ = ranked(fzE, idE, _NPL_LAM)
        diag['n_pass2_E'] = len(idE); diag['S_E'] = float(out_sE[0]) if out_sE else 0.0
        diag['top1_changed'] = bool(out and outE and out_k[0] != out_kE[0])
        out, out_s, out_k = outE, out_sE, out_kE
    diag['n_listed'] = len(out)
    diag['secs'] = time.time() - t0
    return mid, out, out_s, out_k, diag
