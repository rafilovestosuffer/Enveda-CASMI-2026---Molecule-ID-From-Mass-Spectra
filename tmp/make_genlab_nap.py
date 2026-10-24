"""Writes EXP/EXP002/dreamsfp/genlab_nap.py from genlab_net2.py's setup, query and network blocks (verbatim) plus the
network-consistency re-rank evaluation (expA160, D-2026-10-24-09)."""
from pathlib import Path

src = Path('EXP/EXP002/dreamsfp/genlab_net2.py').read_text(encoding='utf-8').splitlines(keepends=True)
setup = ''.join(src[19:103])          # imports .. mol_z (lines 20-103), verbatim
assert setup.startswith('import os, sys, json') and 'def mol_z' in setup
qload = ''.join(src[247:298])         # queries, query data, pass 1 and the spectral network (lines 248-298)
assert qload.startswith('Q = pd.read_parquet') and "log('spectral edges'" in qload
HEAD = '''"""expA160 relative-hidden NPX lab v4 (D-2026-10-24-09): network-consistency re-rank (network annotation propagation)
for molecules whose structure IS in the candidate pool (class-2 setting), on the organizer's 250 NP examples.

Setup, queries and the spectral network are genlab_net2.py's (expA157) verbatim; its pass 1 is kept with each X's
+-10 ppm pool window ranked by FPNet A+B f.z. Re-rank of X's top K = 50 candidates with a consensus term
C(c) = sum_Y sim(X, Y) * Tanimoto(c, pred(Y)) / sum_Y sim(X, Y) over X's spectral neighbours Y (hybrid_sim >= 0.3,
|dm| <= 200 Da; pred(Y) = Y's own pass-1 top-1, never X's data), on the pool fingerprint bits:
  form Z (score scale): z-standardised f.z over the top K + lam * C;
  form R (rank scale, the production-like form): 1 / (3 + base rank) + mu * C;
  variants P1 (pred(Y)), T3 (Y's top 3 weighted by softmax f.z), ORC (Y's true structure, upper bound).
Parameters are chosen by 2-fold cross-validation over connected components of the network; PASS rule in the summary.
usage: python genlab_nap.py --cfg cfg.json  (keys: v4code, sc, pool, sim1x, d2, v3mod, out_dir)
"""
'''
PASS1 = r'''
# ---- pass 1 keeping each window (genlab_net2's pass 1 + the ranked window)
n_ok = 0; WIN = {}
for sid, d in D.items():
    win = P.window(d['target'], E.cfg.ppm_win)
    if not len(win):
        d['pred'] = None; continue
    z = mol_z(d['spectra'], bank_ab)
    fz = P.fps(win).astype(np.float32) @ z
    o = np.argsort(-fz, kind='stable')
    WIN[sid] = (win[o].astype(np.int64), fz[o].astype(np.float64))
    top = int(win[o[0]])
    d['pred'] = P.smiles[top]; d['pred_pid'] = top; d['pred_ok'] = bool(P.key[top] == d['key']); n_ok += int(d['pred_ok'])
    d['top3'] = [(int(win[o[k]]), float(fz[o[k]])) for k in range(min(3, len(o)))]
log(f'pass 1: A+B top-1 correct {n_ok} / {len(D)}')
'''
NAP = r'''

K = 50
def fpb(pids):
    return P.fps(np.asarray(pids, np.int64)).astype(np.float32)
def tanimoto(A, b):
    inter = A @ b
    return inter / (A.sum(1) + b.sum() - inter + 1e-9)
TRUE_FP = {}
for sid, d in D.items():
    pid = k2pid.get(d['key'], -1)
    if pid >= 0:
        TRUE_FP[sid] = fpb([pid])[0]
rows = []
for sid in sids:
    if sid not in WIN:
        continue
    d = D[sid]; win, fz = WIN[sid]
    tk = d['key']; tpid = k2pid.get(tk, -1)
    rk = np.flatnonzero(win == tpid); base_rank = int(rk[0]) + 1 if len(rk) else 0
    nb = [(y, s) for y, s in NB[sid] if y in WIN]
    top = win[:K]; F = fpb(top); fzk = fz[:K]
    cons = {}
    if nb:
        w = np.array([s for _, s in nb], np.float64)
        for var in ('P1', 'T3', 'ORC'):
            acc = np.zeros(len(top))
            for (y, s) in nb:
                if var == 'P1':
                    acc += s * tanimoto(F, fpb([D[y]['pred_pid']])[0])
                elif var == 'T3':
                    t3 = D[y]['top3']; ww = np.exp(np.array([f for _, f in t3]) - max(f for _, f in t3)); ww /= ww.sum()
                    acc += s * sum(wk * tanimoto(F, fpb([p])[0]) for (p, _), wk in zip(t3, ww))
                elif y in TRUE_FP:
                    acc += s * tanimoto(F, TRUE_FP[y])
            cons[var] = acc / w.sum()
    rows.append(dict(sid=sid, base_rank=base_rank, n_nb=len(nb), in_top=int(0 < base_rank <= K),
                     margin=float(fzk[0] - fzk[1]) if len(fzk) > 1 else 0.0,
                     zf=((fzk - fzk.mean()) / (fzk.std() + 1e-9)).tolist(), cons={k: v.tolist() for k, v in cons.items()},
                     tpos=int(rk[0]) if len(rk) else -1))
log('re-rank rows', len(rows), '| with neighbours', sum(r['n_nb'] > 0 for r in rows), '| truth in top', K, sum(r['in_top'] for r in rows))


def new_rank(r, form, par, var):
    if r['base_rank'] == 0:
        return 0
    if r['n_nb'] == 0 or not r['in_top'] or var not in r['cons']:
        return r['base_rank']
    c = np.asarray(r['cons'][var]); n = len(c)
    base = np.asarray(r['zf']) if form == 'Z' else 1.0 / (3.0 + np.arange(1, n + 1))
    s = base + par * c
    t = r['tpos']
    return int(1 + (s > s[t]).sum() + ((s == s[t]) & (np.arange(n) < t)).sum())


def mrr(ranks):
    ranks = np.asarray(ranks)
    return float(np.where((ranks >= 1) & (ranks <= 25), 1.0 / np.maximum(ranks, 1), 0.0).mean())


GRID = {'Z': [0.25, 0.5, 1.0, 2.0, 4.0, 8.0], 'R': [0.02, 0.05, 0.1, 0.2, 0.4, 0.8]}
par_ = {s: s for s in sids}                          # 2-fold split by connected components of the spectral network
def root(a):
    while par_[a] != a:
        par_[a] = par_[par_[a]]; a = par_[a]
    return a
for a in sids:
    for b, _s in NB[a]:
        ra, rb = root(a), root(b)
        if ra != rb:
            par_[ra] = rb
comps = sorted(set(root(s) for s in sids)); rng = np.random.default_rng(0); rng.shuffle(comps)
fold_of_comp = {c: i % 2 for i, c in enumerate(comps)}
fold = np.array([fold_of_comp[root(r['sid'])] for r in rows])
base = np.array([r['base_rank'] for r in rows])
summ = dict(n=len(rows), with_neighbours=int(sum(r['n_nb'] > 0 for r in rows)), base_top1=int((base == 1).sum()),
            base_mrr=round(mrr(base), 4))
for var in ('P1', 'T3', 'ORC'):
    for form in ('Z', 'R'):
        full = {p: np.array([new_rank(r, form, p, var) for r in rows]) for p in GRID[form]}
        cv = base.copy(); chosen = []
        for f in (0, 1):
            tr = fold != f
            best = max(GRID[form], key=lambda p: (mrr(full[p][tr]), -p))
            chosen.append(best); cv[fold == f] = full[best][fold == f]
        summ[f'{var}_{form}'] = dict(cv_top1=int((cv == 1).sum()), cv_mrr=round(mrr(cv), 4), chosen=chosen,
                                     cv_top1_gain_pts=round(100 * ((cv == 1).mean() - (base == 1).mean()), 2),
                                     cv_mrr_gain=round(mrr(cv) - mrr(base), 4),
                                     by_par={str(p): [int((full[p] == 1).sum()), round(mrr(full[p]), 4)] for p in GRID[form]})
pr = summ['P1_R']
summ['pass_rule'] = 'P1_R: CV top-1 gain >= +2.0 points AND CV MRR gain > 0'
summ['nap_adopted'] = bool(pr['cv_top1_gain_pts'] >= 2.0 and pr['cv_mrr_gain'] > 0)
os.makedirs(C['out_dir'], exist_ok=True)
pd.DataFrame([{k: v for k, v in r.items() if k not in ('zf', 'cons')} for r in rows]).to_parquet(
    os.path.join(C['out_dir'], 'naplab.parquet'), index=False)
json.dump(dict(summary=summ, seconds=round(time.time() - T0)), open(os.path.join(C['out_dir'], 'naplab.json'), 'w'), indent=1)
log('SUMMARY', json.dumps(summ))
'''
q_part = qload[:qload.index('# ---- pass 1')]
net_part = qload[qload.index('# ---- spectral network'):]
code = HEAD + setup + '\n\n' + q_part + PASS1 + net_part + NAP
Path('EXP/EXP002/dreamsfp/genlab_nap.py').write_text(code, encoding='utf-8')
compile(code, 'genlab_nap.py', 'exec')
print('written', len(code))
