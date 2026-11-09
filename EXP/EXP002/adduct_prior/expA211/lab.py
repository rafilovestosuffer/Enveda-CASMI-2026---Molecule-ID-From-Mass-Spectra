# expA211 (reports/expA211_prereg_2026-11-10.md): adduct / polarity pattern prior on the HOLD-180 fwd_hold panels.
# Kaggle CPU via gpu.cmd. Inputs: competition train.parquet (/kaggle/input), private HF panel data/enveda-holdpanel/.
# Writes $OUT_DIR/metrics.json (verdict inputs) and per-candidate LL parquet.
import os, sys, glob, json, time, math, random
import numpy as np, pandas as pd
import pyarrow.dataset as ds
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, MACCSkeys, Descriptors, rdMolDescriptors
import lightgbm as lgb
RDLogger.DisableLog('rdApp.*')
t0 = time.time()
OUT = os.environ.get('OUT_DIR', 'outputs'); os.makedirs(OUT, exist_ok=True)
DATA = os.path.join(os.environ.get('DATA_DIR', 'data'), 'enveda-holdpanel')
sys.path.insert(0, DATA)
from fwd_hold_eval import zs, rr_of, ci   # expA55 functions, unchanged

LABELS = {'MH': '[M+H]+', 'MmH': '[M-H]-', 'FA': '[M+CH2O2-H]-', 'Na': '[M+Na]+', 'NH4': '[M+NH4]+'}
R_KEEP = {'MH': 0.968, 'MmH': 0.826, 'FA': 0.708, 'Na': 0.727, 'NH4': 0.75}
WGRID = [0.25, 0.5, 1.0, 2.0]
SMOKE = os.environ.get('SMOKE') == '1'
log = lambda *a: print(f'[{time.time() - t0:6.0f}s]', *a, flush=True)

# ---------------- panels ----------------
P = {}
for half in ('hold', 'h180'):
    C = pd.read_parquet(f'{DATA}/{half}/cands.parquet'); M = pd.read_parquet(f'{DATA}/{half}/mols.parquet')
    models = {n: json.load(open(f'{DATA}/{half}/{f}.json')) for n, f in (('ice', 'ice'), ('gl', 'gl'), ('e1', 'gl_e1'))}
    P[half] = (C, M, models)
    log(half, C.shape, M.shape)
excl = set()
for C, M, _ in P.values():
    excl |= set(M.ik14.astype(str)) | set(M.key.astype(str)) | set(C.ik14.dropna().astype(str)) | set(C.key.dropna().astype(str))
log('excluded keys', len(excl))

# ---------------- training labels ----------------
tr_path = os.environ.get('TRAIN_PARQUET') or sorted(glob.glob('/kaggle/input/**/train.parquet', recursive=True), key=len)[0]
t = ds.dataset(tr_path).to_table(columns=['inchikey14', 'normalized_smiles', 'adduct'],
                                 filter=ds.field('ingest_lib') == 'enveda-180').to_pandas()
t = t[~t.adduct.astype(str).str.startswith('[2M')]
g = t.groupby('inchikey14').agg(smi=('normalized_smiles', 'first'), ads=('adduct', lambda s: set(s)))
n_all = len(g)
g = g[~g.index.isin(excl)]
if SMOKE:
    g = g.sample(3000, random_state=0)
assert not (set(g.index) & excl)
log('training molecules', len(g), 'of', n_all)
Y = pd.DataFrame({k: g.ads.map(lambda s, a=a: a in s).astype(int) for k, a in LABELS.items()}, index=g.index)
log('label rates', Y.mean().round(4).to_dict())

FR = [(n, f) for n, f in Descriptors.descList if n.startswith('fr_')]
def feats(smi):
    m = Chem.MolFromSmiles(smi) if isinstance(smi, str) else None
    if m is None:
        return None
    fp = AllChem.GetHashedMorganFingerprint(m, 2, nBits=1024)
    v = np.zeros(1024, np.float32)
    for i, c in fp.GetNonzeroElements().items():
        v[i] = c
    mac = np.array(list(MACCSkeys.GenMACCSKeys(m)), np.float32)
    fr = np.array([f(m) for _, f in FR], np.float32)
    ds_ = np.array([Descriptors.MolLogP(m), rdMolDescriptors.CalcTPSA(m), rdMolDescriptors.CalcNumHBD(m),
                    rdMolDescriptors.CalcNumHBA(m), m.GetNumHeavyAtoms(), Chem.GetFormalCharge(m)], np.float32)
    return np.concatenate([v, mac, fr, ds_])
def featmat(smis):
    rows, ok = [], []
    for s in smis:
        f = feats(s)
        ok.append(f is not None)
        rows.append(f if f is not None else None)
    dim = next(r for r in rows if r is not None).shape[0]
    X = np.full((len(rows), dim), np.nan, np.float32)
    for i, r in enumerate(rows):
        if r is not None:
            X[i] = r
    return X, np.array(ok)

Xtr, ok = featmat(g.smi.tolist())
Xtr, Y = Xtr[ok], Y[ok]
log('train features', Xtr.shape)
rng = np.random.default_rng(211)
va = rng.random(len(Xtr)) < 0.05
boosters, auc = {}, {}
from sklearn.metrics import roc_auc_score
for k in LABELS:
    params = dict(objective='binary', learning_rate=0.05, num_leaves=63, feature_fraction=0.5, bagging_seed=211,
                  seed=211, verbose=-1, num_threads=os.cpu_count())
    b = lgb.train(params, lgb.Dataset(Xtr[~va], Y[k].values[~va]), num_boost_round=50 if SMOKE else 500)
    auc[k] = float(roc_auc_score(Y[k].values[va], b.predict(Xtr[va]))) if Y[k].values[va].std() > 0 else float('nan')
    boosters[k] = b
    log('label', k, 'AUC', round(auc[k], 4))

# ---------------- candidate probabilities ----------------
def probs(smis):
    X, okc = featmat(smis)
    out = {k: np.where(okc, np.clip(boosters[k].predict(np.nan_to_num(X)), 0.01, 0.99), np.nan) for k in LABELS}
    return pd.DataFrame(out, index=smis)

def labels_of(mrow, thin, rng_t):
    ac = json.loads(mrow.adduct_counts) if isinstance(mrow.adduct_counts, str) else {}
    y = {k: int(a in ac and ac[a] > 0) for k, a in LABELS.items()}
    if thin:
        y = {k: int(v and rng_t.random() < R_KEEP[k]) for k, v in y.items()}
    return y

def ll(pr, y, calib):
    s = np.zeros(len(pr))
    for k in LABELS:
        p = pr[k].to_numpy() * (R_KEEP[k] if calib else 1.0)
        s += y[k] * np.log(p) + (1 - y[k]) * np.log(1 - p)
    return s

def run_half(half, thin, calib, w_list, perm_seed=None):
    C, M, models = P[half]
    C = C[C.rank_fz < 25].copy()          # = fwd_hold_eval build_lists(base='fz')
    if SMOKE:
        C = C[C.mid.isin(M.mid.head(100))]
    pr = probs(C.smiles.drop_duplicates().tolist())
    rng_t = np.random.default_rng(0)
    labs = {r.mid: labels_of(r, thin, rng_t) for r in M.itertuples(index=False)}
    if perm_seed is not None:
        mids = list(labs); sh = mids[:]; random.Random(perm_seed).shuffle(sh)
        labs = {m: labs[s] for m, s in zip(mids, sh)}
    res = {w: [] for w in [0.0] + w_list}
    rows1 = {w: [] for w in w_list}
    for m, gm in C.groupby('mid', sort=False):
        gm = gm.sort_values('rank_fz')
        smis = gm.smiles.tolist()
        base = zs(gm.fz.to_numpy(np.float64))
        for name, d in models.items():
            dm = d.get(m) or {}
            base = base + zs(np.array([float(dm[s]) if dm.get(s) is not None else np.nan for s in smis]))
        L = ll(pr.loc[smis], labs[m], calib)
        keys = gm.taut_key.where(gm.taut_key.notna(), None).tolist(); tr_ = gm.is_truth_taut.to_numpy(bool)
        for w in res:
            o = np.argsort(-(base + w * zs(L)), kind='stable')
            res[w].append(rr_of(o, tr_, keys, 25))
    return {w: np.array(v) for w, v in res.items()}

out = dict(train_molecules=int(len(Xtr)), auc=auc, seconds_train=round(time.time() - t0))
# dev: choose w (test-like)
dev = run_half('hold', True, True, WGRID)
out['dev'] = {str(w): float(v.mean()) for w, v in dev.items()}
w_star = max(WGRID, key=lambda w: dev[w].mean())
out['w_star'] = w_star
log('dev', out['dev'], 'w*', w_star)
# confirm (test-like), primary
cf = run_half('h180', True, True, [w_star])
d = cf[w_star] - cf[0.0]
lo, hi = ci(d, 10000, 0)
out['confirm'] = dict(base=float(cf[0.0].mean()), arm=float(cf[w_star].mean()), delta=float(d.mean()), ci=[lo, hi],
                      rank1_gain=int(((cf[w_star] == 1) & (cf[0.0] < 1)).sum()), rank1_loss=int(((cf[0.0] == 1) & (cf[w_star] < 1)).sum()),
                      wins=int((d > 0).sum()), losses=int((d < 0).sum()), n=int(len(d)))
# provenance control (labels permuted across confirm molecules)
pc = run_half('h180', True, True, [w_star], perm_seed=1)
dp = pc[w_star] - pc[0.0]
out['control_perm'] = dict(delta=float(dp.mean()), ci=list(ci(dp, 10000, 0)))
# reported only: unthinned on confirm
un = run_half('h180', False, False, [w_star])
du = un[w_star] - un[0.0]
out['confirm_unthinned'] = dict(delta=float(du.mean()), ci=list(ci(du, 10000, 0)))
c = out['confirm']
ok = (c['delta'] > 0 and c['ci'][0] > 0 and c['rank1_gain'] >= c['rank1_loss'] and out['control_perm']['delta'] <= c['delta'] / 3)
out['verdict'] = 'PASS' if ok else 'FAIL'
out['seconds'] = round(time.time() - t0)
json.dump(out, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(out, indent=1), flush=True)
