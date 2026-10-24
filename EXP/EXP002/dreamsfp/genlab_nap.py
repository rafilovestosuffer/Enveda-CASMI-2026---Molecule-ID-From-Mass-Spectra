"""expA160 relative-hidden NPX lab v4 (D-2026-10-24-09): network-consistency re-rank (network annotation propagation)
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
import os, sys, json, time, glob, argparse, subprocess
import numpy as np, pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument('--cfg', required=True); A = ap.parse_args()
C = json.load(open(A.cfg))
T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)
try:
    import rdkit
    assert rdkit.__version__ == '2026.03.3', rdkit.__version__
except (ImportError, AssertionError):
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.3.3'], check=True)
import rdkit                                        # noqa: E402
log('rdkit', rdkit.__version__)
VC = C['v4code']
if os.path.basename(VC.rstrip('/')) == 'casmi':
    VC = os.path.dirname(VC.rstrip('/'))
sys.path.insert(0, VC)
W = '/tmp/genlab_work'; os.makedirs(W, exist_ok=True)
for d, names in ((C['sc'], ['spec_mz.npy', 'spec_it.npy', 'spec_off.npy', 'spec_meta.parquet']),
                 (C['pool'], ['pool_meta.parquet', 'pool_fp.npy', 'pool_frag_off.npy', 'pool_frag_mass.npy', 'fp_bits.npy',
                              'train_structs.parquet', 'train_fp_sel.npy'])):
    for n in names:
        if not os.path.exists(f'{W}/{n}'):
            os.symlink(os.path.join(d, n), f'{W}/{n}')
import torch                                        # noqa: E402
from casmi.library import Library                   # noqa: E402
from casmi.pool import Pool                         # noqa: E402
from casmi.engine import Engine, EngineCfg          # noqa: E402
from casmi import fpnet, chem, derive               # noqa: E402
from casmi import spectra as spmod                  # noqa: E402
from casmi.spectra import merge_spectra             # noqa: E402
import casmi.dreams_model as dm                     # noqa: E402
dm.patch_fpnet_load_model()
torch.set_num_threads(os.cpu_count() or 4)
L = Library(W); P = Pool(W)
tfp = np.load(f'{W}/train_fp_sel.npy')
E = Engine(L, P, tfp, EngineCfg(generate=True), None)
bank_d2 = fpnet.ModelBank([C['d2']], device='cpu')
bank_ab = fpnet.ModelBank(sorted(glob.glob(os.path.join(C['v3mod'], 'fpnet_*.pt'))), device='cpu')
log('engine ready; D2', [type(m).__name__ for m in bank_d2.models], '| A+B', len(bank_ab.models))
pm = pd.read_parquet(f'{W}/pool_meta.parquet', columns=['key', 'pid'])
k2pid = dict(zip(pm.key.values, pm.pid.values.astype(np.int64)))
derive.matching_transforms(0.0, 0.003, 2)
NCM = np.sort(np.array([m for _c, m in derive._COMBOS], np.float64))
MIN_SIM, MAX_DM = 0.3, 200.0


def rule_ok(dm_, tol):
    """dm_ = target - exact mass of the parent structure; tol = engine 1's generation tolerance (24 Oct fix)."""
    p = int(np.clip(np.searchsorted(NCM, dm_), 1, len(NCM) - 1))
    return min(abs(NCM[p] - dm_), abs(NCM[p - 1] - dm_)) <= tol


def items(spectra):
    its = []
    for s in spectra:
        pmz, pit = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        its.append(dict(mz=pmz, it=pit, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                        ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                        n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    itm = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = merge_spectra([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pmz, pit = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        itm.append(dict(mz=pmz, it=pit, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                        ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                        n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    return its, itm


def mol_z(spectra, bank):
    its, itm = items(spectra)
    zs, _ = bank.logits_el(its); zm, _ = bank.logits_el(itm)
    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)



Q = pd.read_parquet(C['sim1x'])
Q = Q[(Q.fold == 'np') & (Q.regime == 'c3')].reset_index(drop=True)
HS = np.array(sorted(set(int(s) for s in Q.sid)), np.int64)
MASK = np.isin(L.sid, HS)
log('queries', len(Q), '| hidden structures', len(HS), '| hidden library spectra', int(MASK.sum()))
meta = L.meta
D = {}
for r in Q.itertuples(index=False):
    qidx = [int(x) for x in r.qidx][:E.cfg.max_query_spectra]
    spectra = [dict(mz=np.asarray(L.mz[L.off[i]:L.off[i + 1]], np.float64), it=np.asarray(L.it[L.off[i]:L.off[i + 1]], np.float64),
                    mode=int(L.mode[i]), adduct=meta.adduct.values[i], prec=float(L.prec[i]), ce=float(meta.ce_mean.values[i]),
                    ce_n=max(1, int(meta.ce_n.values[i]))) for i in qidx]
    nms = (meta.nm.values[qidx] if 'nm' in meta.columns else chem.neutral_mass(L.prec[qidx].astype(np.float64), meta.adduct.values[qidx]))
    nms = nms[np.isfinite(nms)]
    if not len(nms):
        continue
    q = {}
    for md in (1, -1):
        g = [s for s in spectra if s['mode'] == md]
        if g:
            mm, ii = merge_spectra([(s['mz'], s['it']) for s in g])
            qm, qp = spmod.prep_query(np.asarray(mm, np.float64), np.asarray(ii, np.float64), 0.002, 256, 1.0, True)
            q[md] = (qm, qp, float(np.median([s['prec'] for s in g])))
    sid = int(r.sid)
    D[sid] = dict(spectra=spectra, target=float(np.median(nms)), q=q, key=L.struct_key[sid], smiles=L.struct_smiles[sid])
log('query data', len(D))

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
# ---- spectral network over the query set (similarity only; the rule-mass check is applied per parent structure below)
sids = list(D); T = np.array([D[s]['target'] for s in sids])
NB = {s: [] for s in sids}
for a, sa in enumerate(sids):
    for b, sb in enumerate(sids):
        if a == b or abs(T[a] - T[b]) > MAX_DM + 1.0:
            continue
        qa, qb = D[sa]['q'], D[sb]['q']; s = 0.0
        for md in (1, -1):
            if md in qa and md in qb:
                s = max(s, float(spmod.hybrid_sim(qa[md][0], qa[md][1], qb[md][0], qb[md][1], 0.01, 20.0, qa[md][2] - qb[md][2])))
        if s >= MIN_SIM:
            NB[sa].append((sb, round(s, 3)))
log('spectral edges', sum(len(v) for v in NB.values()), '| queries with spectral neighbours', sum(1 for v in NB.values() if v))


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
