"""Writes EXP/EXP002/dreamsfp/genlab_parents.py (lab v9, expA171, D-2026-10-24-21) from genlab_net2.py's setup, generation /
SWAP helpers and query loading (verbatim), plus a parent-selector comparison."""
from pathlib import Path

src = Path('EXP/EXP002/dreamsfp/genlab_net2.py').read_text(encoding='utf-8')
L = src.splitlines(keepends=True)
setup = ''.join(L[19:103])            # imports .. mol_z (verbatim)
helpers = ''.join(L[104:245])         # gen_from_smiles, swaplib load, capped_mass, heavy_of, swap_from_smiles (verbatim)
qload = ''.join(L[247:273])           # queries, hidden structures, query data (verbatim)
assert setup.startswith('import os, sys, json') and 'def mol_z' in setup
assert 'def gen_from_smiles' in helpers and 'def swap_from_smiles' in helpers and helpers.rstrip().endswith('return out_k, out_f')
assert qload.startswith('Q = pd.read_parquet') and "log('query data', len(D))" in qload
HEAD = '''"""expA171 relative-hidden lab v9 (D-2026-10-24-21): which PARENT SELECTOR feeds class-3 generation best?

Same queries, hidden structures and generator as lab v3 (genlab_net2.py, verbatim): the 250 NP examples as class-3 queries,
every NP-example spectrum hidden from engine 1 and every NP-example structure excluded as a parent. For each query, six
parents from each selector, then the SAME generation (engine 1's derive path, 60 products per parent, production filters)
plus SWAP (lab v3's swap_from_smiles, top 100 by D2 f.z):
  SPEC  engine 1's own spectral analogs (Engine.analogs, sim >= gen_min_sim, top gen_n_analog), as production;
  FP    the 6 library structures (|dm| <= 200 Da) with the highest A+B f.z = predicted-fingerprint match to the query;
  UNION SPEC u FP (up to 12 parents);
  ORC   the 6 library structures most Tanimoto-similar (pool bits) to the TRUE structure (ceiling, not realisable).
Recall = truth among the generated candidates; rank = truth's D2 f.z rank in each candidate set. PASS rule in the summary.
usage: python genlab_parents.py --cfg cfg.json  (keys: v4code, sc, pool, sim1x, d2, v3mod, swaplib, out_dir, shard, n_shards)
"""
'''
BODY = r'''

# ---- library structures with a mass (from engine 1's representative spectra) and their pool-bit fingerprints
rep = E.rep
sid_all = np.asarray(rep['sid'], np.int64); mass_all = np.asarray(rep['mass'], np.float64)
_, first = np.unique(sid_all, return_index=True)
LS_SID = sid_all[first]; LS_M = mass_all[first]
o = np.argsort(LS_M); LS_SID, LS_M = LS_SID[o], LS_M[o]
keep = ~np.isin(LS_SID, HS)                          # NP-example structures are test molecules, never parents
LS_SID, LS_M = LS_SID[keep], LS_M[keep]
NB_ = P.nbits
log('library parent structures', len(LS_SID), '| fingerprint bits', NB_)
LS_U = np.unpackbits(E.train_fp[LS_SID], axis=1)[:, :NB_]          # uint8, unpacked once (row order = LS_SID)
LS_POP = LS_U.sum(1).astype(np.float32)
log('library fingerprints unpacked', LS_U.shape, f'{LS_U.nbytes / 1e9:.2f} GB')
def win_scores(lo, hi, vec, tanimoto=False, chunk=20000):
    out = np.empty(hi - lo, np.float32)
    for a in range(lo, hi, chunk):
        b = min(hi, a + chunk)
        x = LS_U[a:b].astype(np.float32) @ vec
        out[a - lo:b - lo] = x / (LS_POP[a:b] + float(vec.sum()) - x + 1e-9) if tanimoto else x
    return out
SHARD, NSH = int(C.get('shard', 0)), int(C.get('n_shards', 1))
sids = [s for i, s in enumerate(D) if i % NSH == SHARD]
log('shard', SHARD, 'of', NSH, '| queries', len(sids))
rows = []
for qi, sid in enumerate(sids):
    t1 = time.time(); d = D[sid]; target, tk = d['target'], d['key']
    tpid = k2pid.get(tk, -1)
    win = P.window(target, E.cfg.ppm_win); win = win[win != tpid]
    excl = set(P.key[c] for c in win)                # pool-window structures are not new answers
    zab = mol_z(d['spectra'], bank_ab); zd2 = mol_z(d['spectra'], bank_d2)
    lo = np.searchsorted(LS_M, target - 200.0, 'left'); hi = np.searchsorted(LS_M, target + 200.0, 'right')
    cand = LS_SID[lo:hi]
    sel = {}
    analogs = E.analogs(d['spectra'], target, MASK, sid, -1)
    sel['SPEC'] = [a[0] for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]
    if len(cand):
        fz = win_scores(lo, hi, zab.astype(np.float32))
        sel['FP'] = [int(cand[i]) for i in np.argsort(-fz, kind='stable')[:6]]
        tfp = P.fps([tpid])[0].astype(np.float32) if tpid >= 0 else None
        sel['ORC'] = ([int(cand[i]) for i in np.argsort(-win_scores(lo, hi, tfp, tanimoto=True), kind='stable')[:6]] if tfp is not None else [])
    else:
        sel['FP'], sel['ORC'] = [], []
    sel['UNION'] = list(dict.fromkeys(sel['SPEC'] + sel['FP']))
    out = dict(sid=sid, n_cand_lib=int(len(cand)), sec=0.0)
    for name in ('SPEC', 'FP', 'UNION', 'ORC'):
        par = [L.struct_smiles[s] for s in sel[name]]
        g = gen_from_smiles(par, target, set(excl))
        keys = [x['key'] for x in g]; fps = [x['fp'] for x in g]
        sk, sf = swap_from_smiles(par, target, tk, zd2, set(excl) | set(keys)) if par else ([], [])
        keys += sk; fps += sf
        out[f'{name}_npar'] = len(par); out[f'{name}_n'] = len(keys); out[f'{name}_gen'] = int(tk in keys)
        if tk in keys:
            fzz = np.stack(fps) @ zd2
            out[f'{name}_rank'] = int(1 + (fzz > fzz[keys.index(tk)]).sum())
        else:
            out[f'{name}_rank'] = -1
    out['sec'] = round(time.time() - t1, 1)
    rows.append(out)
    if (qi + 1) % 10 == 0 or qi == len(sids) - 1:
        R = pd.DataFrame(rows)
        os.makedirs(C['out_dir'], exist_ok=True)
        R.to_parquet(os.path.join(C['out_dir'], f'parentlab_{SHARD}.parquet'), index=False)
        log(f'{qi + 1}/{len(sids)}', {k: int(R[f'{k}_gen'].sum()) for k in ('SPEC', 'FP', 'UNION', 'ORC')}, f'{R.sec.mean():.1f}s/q')
log('done')
'''
code = HEAD + setup + '\n\n' + helpers + '\n\n\n' + qload + BODY
Path('EXP/EXP002/dreamsfp/genlab_parents.py').write_text(code, encoding='utf-8')
compile(code, 'genlab_parents.py', 'exec')
print('written', len(code))
