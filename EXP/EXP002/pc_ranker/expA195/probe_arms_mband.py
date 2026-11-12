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
