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
CFG = dict(SEED=0, MAX_SPEC=6, PC_N1=5000, POP_UNION=200, K_FZ=150, K_POP=50, WORKERS=4, MAX_MOLS=0,
           BUDGET_S=11.0 * 3600, ADDUCTS=['[M+H]+', '[M+NH4]+', '[M-H2O+H]+', '[M-2H2O+H]+', '[M+Na]+', '[M+K]+',
                                         '[M-H]-', '[M-H2O-H]-', '[M+CH2O2-H]-', '[M+Cl]-'])
WORK = '/kaggle/working'
T0 = time.time()
_W = {}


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
    h = split[(split.fold == 'hold') & split.key.isin(nat) & ~split.inchikey14.isin(excl)]
    shard = pd.Series([zlib.crc32(str(k).encode()) % NSHARD == SHARD for k in h.inchikey14], index=h.index)
    h = h.loc[shard]
    ik2key = dict(zip(h.inchikey14, h.key))
    log('shard', SHARD, '/', NSHARD, 'structures', len(h), '| excluded val', len(excl))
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
    pkeys = pm.key.values
    pfp = np.load(os.path.join(pool_dir, 'pool_fp.npy'), mmap_mode='r')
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


if __name__ == '__main__':
    main()
