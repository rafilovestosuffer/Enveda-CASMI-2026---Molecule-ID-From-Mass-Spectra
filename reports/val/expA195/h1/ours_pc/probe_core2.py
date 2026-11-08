"""P_pubchem probe core (lever 3). Embedded verbatim into the Kaggle notebook (written to /kaggle/working and imported,
so worker processes can import it) and imported directly by the local smoke test.

Per molecule:
  1. f.z logits of the A+B FPNet ensemble, exactly like Engine.model_logits: z = 0.5 * (mean per-spectrum logits +
     mean per-polarity merged-spectrum logits); models averaged inside ModelBank.
  2. PubChem window: +-10 ppm around the target neutral mass (median over the molecule's spectra), no subsampling.
  3. pass 1 (src/casmi/pubchem.py tier): partial f.z on the ECFP4 block of the selected bits, keep top PC_N1 = 1000.
  4. pass 2: full selected-bit fingerprints, full f.z, sort descending.
  5. walk down the f.z order, compute the metric score key (tautomer-canonical InChIKey14); keep a structure only if
     its key is NOT in the candidate pool (train U COCONUT) and not already listed; stop at 25.
  An empty list becomes the single 'CCO' fallback (never padded).
Reading: sum of reciprocal ranks of PubChem-only truths / ~130 public molecules.
"""
from __future__ import annotations

import os
import time

import numpy as np

PC_N1 = int(os.environ.get('CASMI_PC_N1', 5000))   # ours: overridable from CFG['PC_N1']
PPM = 10.0
K = int(os.environ.get('CASMI_PC_K', 25))   # ours: list depth, raised for PC_JOIN_N

_W = {}


# ------------------------------------------------------------------------------------------ model part (main process)
def molecule_logits(bank, spectra):
    """spectra: list of dict(mz, it, mode, adduct, prec, ce, ce_n). Returns z_avg (nbits,) float32 or None."""
    from casmi import chem, fpnet
    from casmi.spectra import merge_spectra
    items_s = []
    for s in spectra:
        pm, pi = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        items_s.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                            ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                            n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    items_m = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = merge_spectra([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        adducts = [s['adduct'] for s in grp]
        ad = max(adducts, key=adducts.count)          # deterministic tie-break (first occurrence)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    if not items_s:
        return None
    zs, _ = bank.logits_el(items_s)
    zm, _ = bank.logits_el(items_m)
    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


# ------------------------------------------------------------------------------------------ PubChem part (workers)
def init_worker(pc_dir, bits_path, pool_meta_path, code_dir=None):
    import sys
    if code_dir and code_dir not in sys.path:
        sys.path.insert(0, code_dir)
    import pandas as pd
    from casmi import chem
    _W['chem'] = chem
    _W['mass'] = np.load(os.path.join(pc_dir, 'pc_mass.npy'), mmap_mode='r')
    _W['off'] = np.load(os.path.join(pc_dir, 'pc_off.npy'), mmap_mode='r')
    _W['buf'] = np.load(os.path.join(pc_dir, 'pc_smiles.npy'), mmap_mode='r')
    bits = np.load(bits_path)
    _W['bits'] = bits
    _W['sel_e'] = np.where(bits < 4096)[0]
    _W['raw_e'] = bits[_W['sel_e']]
    _W['pool_keys'] = set(pd.read_parquet(pool_meta_path, columns=['key']).key.values.tolist())
    _drop = os.environ.get('CASMI_DROP_KEYS')      # ours (EXP002 dbdrop validation): these keys count as NOT in the
    if _drop and os.path.exists(_drop):            # pool, so the PubChem channel may return them; unset = unchanged
        _W['pool_keys'] -= set(open(_drop).read().split())
    r = chem._rdkit()
    _W['ecfp4'] = r['gen'].GetMorganGenerator(radius=2, fpSize=4096)
    _W['Chem'] = r['Chem']


def _window(target):
    tol = target * PPM * 1e-6
    a = int(np.searchsorted(_W['mass'], target - tol, 'left')); b = int(np.searchsorted(_W['mass'], target + tol, 'right'))
    off = np.asarray(_W['off'][a:b + 1]).astype(np.int64)
    if b <= a:
        return []
    raw = bytes(_W['buf'][off[0]:off[-1]])
    base = off[0]
    return [raw[off[i] - base:off[i + 1] - base].decode('ascii') for i in range(b - a)]


def probe_one(task):
    """task = (molecule_id, target_mass, z (nbits,) float32). Returns (molecule_id, [smiles], [f.z], [score keys], diag dict)."""
    mid, target, z = task
    t0 = time.time()
    chem = _W['chem']; Chem = _W['Chem']; gen = _W['ecfp4']
    smis = _window(float(target))
    n = len(smis)
    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0)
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
    bits = _W['bits']
    fz, idx = [], []
    for i in top1:
        fp = chem.raw_fingerprint(smis[i])
        if fp is None:
            continue
        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))
    diag['n_pass2'] = len(idx)
    order = np.argsort(-np.asarray(fz), kind='stable')
    out, out_fz, out_k, seen = [], [], [], set()
    for o in order:
        s = smis[idx[o]]
        k = chem.score_key(s)
        diag['n_keyed'] += 1
        if k is None or k in seen:
            continue
        seen.add(k)
        if k in _W['pool_keys']:
            diag['n_in_pool'] += 1
            continue
        out.append(s); out_fz.append(float(fz[o])); out_k.append(k)
        if len(out) >= K:
            break
    diag['n_listed'] = len(out)
    diag['secs'] = time.time() - t0
    return mid, out, out_fz, out_k, diag

# ==== ours: PubChem-channel popularity prior, from wangpenghua's public notebook casmi26-v29-fusion-pop-glmh
# (Apache-2.0, 'v17 patch'), renamed so the original probe stays the default; active only when
# CASMI_POP_DIR is set and CASMI_POP_LAM > 0 (CFG['PC_POP_LAM']). ====

# ---- v17 patch: popularity prior (log1p SID + log1p PMID from PubChem, mapped onto this store by stereo-stripped SMILES) ----
_POP_DIR = os.environ.get('CASMI_POP_DIR'); _POP_LAM = float(os.environ.get('CASMI_POP_LAM', '0')); _POP_UNION = int(os.environ.get('CASMI_POP_UNION', '0'))
_init_worker0 = init_worker
_probe_one0 = probe_one


def init_worker_pop(pc_dir, bits_path, pool_meta_path, code_dir=None):
    _init_worker0(pc_dir, bits_path, pool_meta_path, code_dir)
    if _POP_DIR:
        ls = np.load(os.path.join(_POP_DIR, 'pc_lsid.npy'), mmap_mode='r')
        lp = np.load(os.path.join(_POP_DIR, 'pc_lpmid.npy'), mmap_mode='r')
        if len(ls) == len(_W['mass']) == len(lp):      # ours: arrays must be row-aligned with the PubChem tier
            _W['ls'], _W['lp'] = ls, lp
        else:
            print('popularity arrays not aligned with the PubChem tier -> prior off', len(ls), len(_W['mass']), flush=True)


def probe_one_pop(task):
    mid, target, z = task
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
    if use_pop and _POP_UNION > 0:
        pp = np.where(ok, pop, -np.inf); ku = min(_POP_UNION, int(ok.sum()))
        top1 = np.union1d(top1, np.argpartition(-pp, ku - 1)[:ku])
    bits = _W['bits']
    fz, idx = [], []
    for i in top1:
        fp = chem.raw_fingerprint(smis[i])
        if fp is None:
            continue
        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))
    diag['n_pass2'] = len(idx)
    if not idx:
        diag['secs'] = time.time() - t0
        return mid, [], [], [], diag
    fz = np.asarray(fz, np.float64); idx = np.asarray(idx)
    keyc = {}
    def key(j):
        if j not in keyc:
            keyc[j] = chem.score_key(smis[idx[j]]); diag['n_keyed'] += 1
        return keyc[j]
    for j in np.argsort(-fz, kind='stable'):        # gate quantity = v16's pc_fz[0] (best non-pool structure by raw f.z)
        k = key(j)
        if k is not None and k not in _W['pool_keys']:
            diag['fz_top'] = float(fz[j]); break
    zf = (fz - fz.mean()) / (fz.std() + 1e-9)
    sc = zf + _POP_LAM * pop[idx]
    order = np.argsort(-sc, kind='stable')
    out, out_s, out_k, seen = [], [], [], set()
    for j in order:
        k = key(j)
        if k is None or k in seen:
            continue
        seen.add(k)
        if k in _W['pool_keys']:
            diag['n_in_pool'] += 1
            continue
        out.append(smis[idx[j]]); out_s.append(float(sc[j])); out_k.append(k)
        if len(out) >= K:
            break
    diag['n_listed'] = len(out)
    diag['secs'] = time.time() - t0
    return mid, out, out_s, out_k, diag

if _POP_DIR and _POP_LAM > 0:                 # ours: switch the channel over to the popularity variants
    init_worker, probe_one = init_worker_pop, probe_one_pop


# ==== ours (EXP002 S1): learned PubChem-tier ranker. Active only when CASMI_S1_MODELS is set (glob of tree json files,
# s1_feats.export_trees of the EXP/EXP002/pc_ranker/train_s1.py LightGBM models) on top of the popularity variant. Candidate set and features mirror
# pc_dump.probe: per metric key its best-f.z shortlist row, keys not in the pool, top S1_K_FZ by f.z U top S1_K_POP
# by popularity. Keys are computed lazily (fz walk + popularity walk) instead of for the whole shortlist, which keeps
# the cost near the original probe. The returned scores are the original score distribution re-assigned in S1 order,
# so downstream ICE/GLACIER re-ranks keep their scale and the gate (fz_top) is unchanged. ====
_S1_MODELS = os.environ.get('CASMI_S1_MODELS')
S1_K_FZ = int(os.environ.get('CASMI_S1_K_FZ', 150)); S1_K_POP = int(os.environ.get('CASMI_S1_K_POP', 50))


_s1_base_init = globals().get('init_worker_pop', init_worker)   # vendor: init_worker_pop; v18 embed: its init_worker
_s1_base_probe = globals().get('probe_one_pop', probe_one)


def init_worker_s1(pc_dir, bits_path, pool_meta_path, code_dir=None):
    import glob as _g
    _s1_base_init(pc_dir, bits_path, pool_meta_path, code_dir)
    try:
        for k in ('lpatent', 'np', 'cid'):
            _W['s1_' + k] = np.load(os.path.join(_POP_DIR, f'pc_{k}.npy'), mmap_mode='r')
            assert len(_W['s1_' + k]) == len(_W['mass']), k
        import json as _json
        import s1_feats                              # numpy trees: lightgbm/OpenMP deadlocks in forked workers (c006 v1)
        _W['s1_models'] = [s1_feats.TreeModel(_json.load(open(p))) for p in sorted(_g.glob(_S1_MODELS))]
        assert _W['s1_models'], _S1_MODELS
        _W['s1_feats'] = _W['s1_models'][0].feature_name()
        assert 'ls' in _W
    except Exception as e:                          # S1 off in this worker: production probe, never a dead channel
        print('S1 init failed -> production probe', repr(e)[:200], flush=True)
        _W['s1_off'] = True


def probe_one_s1(task):
    if _W.get('s1_off'):
        return _s1_base_probe(task[:3])
    mid, target, z, best_pool_fz = task
    t0 = time.time()
    import pandas as pd
    import s1_feats
    chem = _W['chem']; Chem = _W['Chem']; gen = _W['ecfp4']
    tol = float(target) * PPM * 1e-6
    a0 = int(np.searchsorted(_W['mass'], float(target) - tol, 'left'))
    smis = _window(float(target))
    n = len(smis)
    diag = dict(molecule_id=mid, n_window=n, n_pass1=0, n_pass2=0, n_keyed=0, n_in_pool=0, n_listed=0, fz_top=None, s1=0)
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
    pop = np.asarray(_W['ls'][a0:a0 + n], np.float32) + np.asarray(_W['lp'][a0:a0 + n], np.float32)
    pp = np.where(ok, pop, -np.inf); ku = min(_POP_UNION or 200, int(ok.sum()))
    top1 = np.union1d(top1, np.argpartition(-pp, ku - 1)[:ku])
    bits = _W['bits']
    fz, idx = [], []
    for i in top1:
        fp = chem.raw_fingerprint(smis[i])
        if fp is None:
            continue
        fz.append(float(fp[bits].astype(np.float32) @ z)); idx.append(int(i))
    diag['n_pass2'] = len(idx)
    if not idx:
        diag['secs'] = time.time() - t0
        return mid, [], [], [], diag
    fz = np.asarray(fz, np.float64); idx = np.asarray(idx)
    keyc = {}
    def key(j):
        if j not in keyc:
            keyc[j] = chem.score_key(smis[idx[j]]); diag['n_keyed'] += 1
        return keyc[j]
    zf = (fz - fz.mean()) / (fz.std() + 1e-9)
    sc = zf + _POP_LAM * pop[idx]
    best = {}                                       # key -> its best-f.z shortlist position (j)
    seen_pool = set()
    for j in np.argsort(-fz, kind='stable'):
        k = key(j)
        if k is None or k in best or k in seen_pool:
            continue
        if k in _W['pool_keys']:
            seen_pool.add(k); diag['n_in_pool'] += 1
            continue
        if diag['fz_top'] is None:
            diag['fz_top'] = float(fz[j])
        best[k] = j
        if len(best) >= S1_K_FZ:
            break
    npop = 0
    for j in np.argsort(-pop[idx], kind='stable'):
        if npop >= S1_K_POP:
            break
        k = key(j)
        if k is None or k in seen_pool or k in _W['pool_keys']:
            continue
        if k not in best:
            best[k] = j
        npop += 1
    if not best:
        diag['secs'] = time.time() - t0
        return mid, [], [], [], diag
    keys = list(best); js = np.asarray([best[k] for k in keys], np.int64)
    f = fz[js]
    fzr = (-f).argsort(kind='stable').argsort()
    r = a0 + idx[js]
    rows = pd.DataFrame(dict(mid=mid, smiles=[smis[idx[j]] for j in js], fz=f, fz_rank=fzr,
                             part=sc1[idx[js]].astype(np.float64), lsid=np.asarray(_W['ls'][r], np.float64),
                             lpmid=np.asarray(_W['lp'][r], np.float64),
                             lpatent=np.asarray(_W['s1_lpatent'][r], np.float64),
                             npbits=np.asarray(_W['s1_np'][r]).astype(np.int64), has_cid=np.asarray(_W['s1_cid'][r]) > 0))
    meta = pd.DataFrame([dict(mid=mid, fz_mean=float(fz.mean()), fz_std=float(fz.std()), best_pool_fz=best_pool_fz,
                              n_window=n, n_short=len(idx))])
    try:
        X = s1_feats.build_features(rows, meta)[_W['s1_feats']].astype(float)
        s1 = np.mean([b.predict(X) for b in _W['s1_models']], axis=0)
        order = np.argsort(-s1, kind='stable')[:K]
        diag['s1'] = 1
    except Exception as e:                          # fall back to the production order on any feature/model error
        diag['s1_error'] = repr(e)[:200]
        order = np.argsort(-sc[js], kind='stable')[:K]
    top = int(np.argmax(sc[js]))                    # v18 gate quantities stay those of the production top item
    diag['S'] = float(sc[js][top]); diag['top_pop'] = float(pop[idx[js[top]]])
    vals = np.sort(sc[js])[::-1][:len(order)]       # original score distribution, re-assigned in S1 order
    out = [smis[idx[js[q]]] for q in order]; out_k = [keys[q] for q in order]; out_s = [float(v) for v in vals]
    diag['n_listed'] = len(out)
    diag['secs'] = time.time() - t0
    return mid, out, out_s, out_k, diag

if _S1_MODELS and _POP_DIR and _POP_LAM > 0:  # ours: S1 on top of the popularity channel
    init_worker, probe_one = init_worker_s1, probe_one_s1
