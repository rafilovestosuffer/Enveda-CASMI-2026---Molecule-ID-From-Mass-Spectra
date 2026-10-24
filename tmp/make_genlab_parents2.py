"""Writes EXP/EXP002/dreamsfp/genlab_parents2.py (lab v10, expA172, D-2026-10-24-22) from genlab_parents.py (lab v9): the
same setup, generation / SWAP helpers, query loading and library-structure arrays (verbatim), plus new parent selectors."""
from pathlib import Path

src = Path('EXP/EXP002/dreamsfp/genlab_parents.py').read_text(encoding='utf-8')
i0 = src.index('import os, sys, json')
i1 = src.index("SHARD, NSH = int(C.get('shard', 0))")
core = src[i0:i1]
assert 'def win_scores' in core and 'LS_U = np.unpackbits' in core and 'def swap_from_smiles' in core
HEAD = '''"""expA172 relative-hidden lab v10 (D-2026-10-24-22): learned spectral similarity as the PARENT SELECTOR for class-3 generation.

Lab v9 (genlab_parents.py) verbatim for queries, hidden structures, generation and ranking: the 250 NP examples as class-3
queries, every NP-example spectrum hidden from engine 1 and every NP-example structure excluded as a parent; per selector six
parents, then engine 1's derive path (60 products per parent, production filters) plus SWAP (top 100 by D2 f.z); recall =
truth among the generated candidates, rank = truth's D2 f.z rank in each candidate set. Selectors:
  SPEC  engine 1's own spectral analogs (as lab v9 / production);
  FPT   the 6 library structures (|dm| <= 200 Da) with the highest soft Tanimoto between the A+B predicted bit
        probabilities and the structure's pool bits (lab v9's FP used the raw f.z dot product);
  FPD   the same with the D2 (DreamsFP) bit probabilities (reported, not gating);
  MS2   the 6 library structures (|dm| <= 200 Da) whose representative spectra have the highest MS2DeepScore cosine to
        any of the query's spectra (dual-mode model, Zenodo 17826815, CC BY 4.0; embeddings from the lab v10 stage-1
        kernel enveda-exp002-ms2ds-embed);
  MS2U  SPEC u MS2 (up to 12 parents);
  ORC   the 6 library structures most Tanimoto-similar (pool bits) to the TRUE structure (ceiling, as lab v9).
Diagnostics per selector: ORC parents recovered (of 6) and the best pool-bit Tanimoto of a selected parent to the truth.
usage: python genlab_parents2.py --cfg cfg.json  (lab v9 keys + ms2ds_dir)
"""
'''
BODY = r'''
# ---- lab v10: MS2DeepScore embeddings (stage-1 kernel output), soft-Tanimoto parents, parent diagnostics
MSD = C['ms2ds_dir']
MS_IDX = np.load(os.path.join(MSD, 'idx.npy'))
MS_EMB = np.load(os.path.join(MSD, 'emb.npy'), mmap_mode='r')
assert np.all(np.diff(MS_IDX) > 0) and len(MS_IDX) == MS_EMB.shape[0]
log('ms2ds embeddings', MS_EMB.shape, MS_EMB.dtype)


def ms_rows(ix):
    ix = np.asarray(ix, np.int64)
    p = np.clip(np.searchsorted(MS_IDX, ix), 0, len(MS_IDX) - 1)
    ok = MS_IDX[p] == ix
    return p, ok


R_IDX = np.asarray(rep['idx'], np.int64); R_SID = np.asarray(rep['sid'], np.int64); R_M = np.asarray(rep['mass'], np.float64)
rkeep = ~MASK[R_IDX] & ~np.isin(R_SID, HS)
R_IDX, R_SID, R_M = R_IDX[rkeep], R_SID[rkeep], R_M[rkeep]
_p, _ok = ms_rows(R_IDX)
log('library representatives', len(R_IDX), '| with an MS2DeepScore embedding', int(_ok.sum()))
assert _ok.mean() > 0.99, 'stage-1 embeddings do not cover the representatives'
R_IDX, R_SID, R_M, R_ROW = R_IDX[_ok], R_SID[_ok], R_M[_ok], _p[_ok]
R_EMB = np.asarray(MS_EMB[R_ROW], np.float16)                     # mass-sorted rows, as rep
log('representative embeddings in memory', R_EMB.shape, f'{R_EMB.nbytes / 1e9:.2f} GB')
QX = {int(r.sid): [int(x) for x in r.qidx][:E.cfg.max_query_spectra] for r in Q.itertuples(index=False)}


def ms2_parents(sid, target, k=6, chunk=40000):
    qp, qok = ms_rows(QX[sid])
    if not qok.any():
        return []
    qe = np.asarray(MS_EMB[qp[qok]], np.float32)
    lo = np.searchsorted(R_M, target - MAX_DM, 'left'); hi = np.searchsorted(R_M, target + MAX_DM, 'right')
    if hi <= lo:
        return []
    best = np.empty(hi - lo, np.float32)
    for a in range(lo, hi, chunk):
        b = min(hi, a + chunk)
        best[a - lo:b - lo] = (R_EMB[a:b].astype(np.float32) @ qe.T).max(1)
    s = R_SID[lo:hi]
    o = np.argsort(-best, kind='stable')
    out = []
    for j in o:
        v = int(s[j])
        if v not in out:
            out.append(v)
            if len(out) >= k:
                break
    return out


def pool_tanimoto(fa, sids):
    if not len(sids):
        return np.zeros(0, np.float32)
    U = np.unpackbits(E.train_fp[np.asarray(sids, np.int64)], axis=1)[:, :NB_].astype(np.float32)
    x = U @ fa
    return x / (U.sum(1) + fa.sum() - x + 1e-9)


SHARD, NSH = int(C.get('shard', 0)), int(C.get('n_shards', 1))
sids = [s for i, s in enumerate(D) if i % NSH == SHARD]
log('shard', SHARD, 'of', NSH, '| queries', len(sids))
NAMES = ('SPEC', 'FPT', 'FPD', 'MS2', 'MS2U', 'ORC')
rows = []
for qi, sid in enumerate(sids):
    t1 = time.time(); d = D[sid]; target, tk = d['target'], d['key']
    tpid = k2pid.get(tk, -1)
    win = P.window(target, E.cfg.ppm_win); win = win[win != tpid]
    excl = set(P.key[c] for c in win)                # pool-window structures are not new answers
    zab = mol_z(d['spectra'], bank_ab); zd2 = mol_z(d['spectra'], bank_d2)
    lo = np.searchsorted(LS_M, target - MAX_DM, 'left'); hi = np.searchsorted(LS_M, target + MAX_DM, 'right')
    cand = LS_SID[lo:hi]
    sel = {}
    analogs = E.analogs(d['spectra'], target, MASK, sid, -1)
    sel['SPEC'] = [a[0] for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]
    tfp = P.fps([tpid])[0].astype(np.float32) if tpid >= 0 else None
    if len(cand):
        pab = (1.0 / (1.0 + np.exp(-zab.astype(np.float64)))).astype(np.float32)
        sel['FPT'] = [int(cand[i]) for i in np.argsort(-win_scores(lo, hi, pab, tanimoto=True), kind='stable')[:6]]
        pd2 = (1.0 / (1.0 + np.exp(-zd2.astype(np.float64)))).astype(np.float32)
        sel['FPD'] = [int(cand[i]) for i in np.argsort(-win_scores(lo, hi, pd2, tanimoto=True), kind='stable')[:6]]
        sel['ORC'] = ([int(cand[i]) for i in np.argsort(-win_scores(lo, hi, tfp, tanimoto=True), kind='stable')[:6]] if tfp is not None else [])
    else:
        sel['FPT'], sel['FPD'], sel['ORC'] = [], [], []
    sel['MS2'] = ms2_parents(sid, target)
    sel['MS2U'] = list(dict.fromkeys(sel['SPEC'] + sel['MS2']))
    out = dict(sid=sid, n_cand_lib=int(len(cand)), sec=0.0)
    orc = set(sel['ORC'])
    for name in NAMES:
        par = [L.struct_smiles[s] for s in sel[name]]
        g = gen_from_smiles(par, target, set(excl))
        keys = [x['key'] for x in g]; fps = [x['fp'] for x in g]
        sk, sf = swap_from_smiles(par, target, tk, zd2, set(excl) | set(keys)) if par else ([], [])
        keys += sk; fps += sf
        out[f'{name}_npar'] = len(par); out[f'{name}_n'] = len(keys); out[f'{name}_gen'] = int(tk in keys)
        out[f'{name}_orc_hits'] = len(orc & set(sel[name]))
        tt = pool_tanimoto(tfp, sel[name]) if tfp is not None else np.zeros(0, np.float32)
        out[f'{name}_best_tan'] = float(tt.max()) if len(tt) else 0.0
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
        R.to_parquet(os.path.join(C['out_dir'], f'parentlab2_{SHARD}.parquet'), index=False)
        log(f'{qi + 1}/{len(sids)}', {k: int(R[f'{k}_gen'].sum()) for k in NAMES}, f'{R.sec.mean():.1f}s/q')
log('done')
'''
code = HEAD + core + BODY
Path('EXP/EXP002/dreamsfp/genlab_parents2.py').write_text(code, encoding='utf-8')
compile(code, 'genlab_parents2.py', 'exec')
print('written', len(code))
