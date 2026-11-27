"""Stage B2 of our own virtual-tier prior v2 (D-2026-11-27-11): v1 (vtlp_train.py) plus route features of the parents.

The published prior (ishankarnick/casmi26-vtlp, no training code) is described by its author as trained leave-one-out on
the pool "from the transform, the parent and simple descriptors". v1 had the transform and simple descriptors but no
parent. v2 adds, per row and over all its (pool parent, transform) routes (stage A2, vtlp_route_shard.py):
  r_kpool_max   max log1p(k), k = the parent's OTHER unique pool derivatives
  r_kpool_lsum  log1p(sum of k over routes)
  r_ktf_max     max log1p(the parent's OTHER unique pool derivatives through the route's transform)
  r_frac_max    max k / (the parent's unique products)
  r_indeg_max   max log1p(OTHER pool structures that derive the parent)
  r_np_max      max parent np_likeness (-10 when the parent has none)
  r_src1..3     any parent from pool source 1 / 2 / 3
  r_train       any parent with a train spectrum (train_sid >= 0)
  r_hv_min/max  parent heavy atoms
  r_nroute      log1p(number of distinct (parent, transform) routes)
Leave-one-out: a positive (a pool structure x derived from pool parent p) is removed from p's derivative counts and from
p's in-degree (inverse transforms make x a parent of p), so positives and vt0 rows see the same quantity: what the pool
says about p WITHOUT x. vt0 rows are not pool structures, so nothing is removed for them.

Labels, sampling, model and diagnostics are v1's: positives = pool structures that are one-step derivatives of another
pool structure; negatives = a seeded sample of vt0 rows; LightGBM in two halves; logit corrected for the sampling rate.
Output: outputs/vt_lp_own.npy (one float16 logit per vt0 row; same name as v1 so the child's loader is unchanged),
outputs/metrics.json (incl. G1-G3 of D-2026-11-27-11). vt_lp_e1.npy, when attached, is read for the comparison only.
"""
import glob
import json
import os
import subprocess
import sys
import time

import numpy as np

T0 = time.time()
OUT = os.environ.get('OUT_DIR', '/kaggle/working' if os.path.isdir('/kaggle/working') else 'outputs')
os.makedirs(OUT, exist_ok=True)
INP = os.environ.get('KAGGLE_INPUT', '/kaggle/input')
S_NEG = int(os.environ.get('VTLP_NEG', '6000000'))
ROUNDS = int(os.environ.get('VTLP_ROUNDS', '600'))
NSHARD = int(os.environ.get('VTLP_NSHARD', '8'))
CHUNK = 2_000_000
rng = np.random.default_rng(0)


def find(pat):
    return sorted(glob.glob(os.path.join(INP, '**', pat), recursive=True))


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


_cp = f'cp{sys.version_info.major}{sys.version_info.minor}'
whl = [w for w in find('rdkit*.whl') if f'-{_cp}-' in os.path.basename(w)]
if whl:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '-q', whl[0]], check=False)
import rdkit  # noqa: E402
from rdkit import Chem, RDLogger  # noqa: E402
RDLogger.DisableLog('rdApp.*')
import pandas as pd  # noqa: E402
import lightgbm as lgb  # noqa: E402

M = dict(version='v2-routes', rdkit=rdkit.__version__, lightgbm=lgb.__version__, neg_sample=S_NEG, rounds=ROUNDS)

# ---------------------------------------------------------------- vt0
vdir = os.path.dirname(find('vt_smiles.npy')[0])
names = json.load(open(os.path.join(vdir, 'vt_tf_names.json')))
NT = len(names)
V = {k: np.load(os.path.join(vdir, f'vt_{k}.npy'), mmap_mode='r') for k in ('smiles', 'off', 'mass', 'npar', 'tfmask')}
NV = len(V['off']) - 1
assert len(V['mass']) == NV and len(V['npar']) == NV and len(V['tfmask']) == NV
for k in ('off', 'mass', 'npar', 'tfmask'):
    V[k] = np.asarray(V[k])
M['vt0_rows'] = int(NV)
log('vt0', NV, 'rows')

# ---------------------------------------------------------------- stage A2 files (exactly one set of NSHARD shards)
def shard_files(prefix):
    fs = find(f'{prefix}*.npz')
    ids = sorted(int(os.path.basename(f)[len(prefix):-4]) for f in fs)
    assert ids == list(range(NSHARD)), (prefix, ids)   # a second attached copy (e.g. stage A's pos*.npz) would double count
    return sorted(fs, key=lambda f: int(os.path.basename(f)[len(prefix):-4]))


route_files, pos_files, par_files = shard_files('routes'), shard_files('pos'), shard_files('par')
ph_files = find('pool_h.npy')
assert len(ph_files) == 1, ph_files
pool_h = np.load(ph_files[0])
pool = pd.read_parquet(find('pool_meta.parquet')[0], columns=['smiles', 'mass', 'n_heavy', 'src', 'train_sid', 'np_likeness'])
NP = len(pool)
assert len(pool_h) == NP
M['stageA2_files'] = [len(route_files), len(pos_files), len(par_files)]

# per-parent unique products
n_uniq = np.zeros(NP, np.float64)
for f in par_files:
    z = np.load(f)
    n_uniq[z['row']] = z['n_unique']

# positives: (product pool row x, parent p, transform t), distinct
par = np.concatenate([np.load(f)['par'] for f in pos_files]).astype(np.int64)
tf = np.concatenate([np.load(f)['tf'] for f in pos_files]).astype(np.int64)
ph = np.concatenate([np.load(f)['prod_h'] for f in pos_files])
o = np.argsort(pool_h, kind='stable'); srt = pool_h[o]
p_ = np.minimum(np.searchsorted(srt, ph), len(srt) - 1)
assert (srt[p_] == ph).all(), 'stage A2 product hash not in pool_h'
prow = o[p_]                                    # first pool row with that canonical SMILES (as v1)
keep = prow != par
prow, par, tf = prow[keep], par[keep], tf[keep]
trip = np.unique(prow * (NP * 64) + par * 64 + tf)
X_, P_, T_ = trip // (NP * 64), (trip // 64) % NP, trip % 64
M['pos_records'] = int(len(prow)); M['pos_triples'] = int(len(trip))
pairs = np.unique(P_ * NP + X_)                 # distinct (parent, pool derivative)
kpool = np.bincount(pairs // NP, minlength=NP).astype(np.float64)      # unique pool derivatives of each parent
indeg = np.bincount(pairs % NP, minlength=NP).astype(np.float64)       # pool structures that derive each structure
ptf = np.unique(P_ * NP * 64 + X_ * 64 + T_)
ktf_keys, ktf_cnt = np.unique(ptf // (NP * 64) * 64 + ptf % 64, return_counts=True)   # (parent, tf) -> unique derivatives


def ktf_of(p, t):
    k = p * 64 + t
    i = np.minimum(np.searchsorted(ktf_keys, k), len(ktf_keys) - 1)
    return np.where(ktf_keys[i] == k, ktf_cnt[i], 0).astype(np.float64)


np_like = pool.np_likeness.to_numpy(np.float64)
np_like = np.where(np.isfinite(np_like), np_like, -10.0)
src = pool.src.to_numpy(np.int64)
trn = (pool.train_sid.to_numpy(np.int64) >= 0).astype(np.float64)
hv = pool.n_heavy.to_numpy(np.float64)
RF_NAMES = ['r_kpool_max', 'r_kpool_lsum', 'r_ktf_max', 'r_frac_max', 'r_indeg_max', 'r_np_max', 'r_src1', 'r_src2',
            'r_src3', 'r_train', 'r_hv_min', 'r_hv_max', 'r_nroute']
NRF = len(RF_NAMES)


def route_values(p, t, k_sub, ktf_sub, indeg_sub):
    """per-route values; *_sub are the leave-one-out subtractions (0 for vt0 rows)"""
    k = np.maximum(kpool[p] - k_sub, 0.0)
    v = np.empty((len(p), NRF), np.float64)
    v[:, 0] = np.log1p(k)
    v[:, 1] = k
    v[:, 2] = np.log1p(np.maximum(ktf_of(p, t) - ktf_sub, 0.0))
    v[:, 3] = k / np.maximum(n_uniq[p], 1.0)
    v[:, 4] = np.log1p(np.maximum(indeg[p] - indeg_sub, 0.0))
    v[:, 5] = np_like[p]
    v[:, 6] = src[p] == 1
    v[:, 7] = src[p] == 2
    v[:, 8] = src[p] == 3
    v[:, 9] = trn[p]
    v[:, 10] = hv[p]
    v[:, 11] = hv[p]
    v[:, 12] = 1.0
    return v


def aggregate(key, v, nout):
    """group rows of v by key (int64, 0..nout-1): max / sum / min per feature as RF_NAMES says"""
    srt_ = np.argsort(key, kind='stable')
    key, v = key[srt_], v[srt_]
    starts = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    out = np.full((nout, NRF), np.nan, np.float32)
    g = key[starts]
    mx = np.maximum.reduceat(v, starts, axis=0)
    sm = np.add.reduceat(v[:, [1, 12]], starts, axis=0)
    mn = np.minimum.reduceat(v[:, [10]], starts, axis=0)
    out[g] = mx.astype(np.float32)
    out[g, 1] = np.log1p(sm[:, 0])
    out[g, 12] = np.log1p(sm[:, 1])
    out[g, 10] = mn[:, 0]
    return out, len(g)


# positives: leave-one-out
x_is_par_of_p = np.isin(X_ * NP + P_, pairs)    # x derives p as well (inverse transform)
vp = route_values(P_, T_, 1.0, 1.0, x_is_par_of_p.astype(np.float64))
J_all = np.unique(X_)
jx = np.searchsorted(J_all, X_)
RFp_all, _ = aggregate(jx, vp, len(J_all))
M['pos_inverse_route_share'] = float(x_is_par_of_p.mean())
log('positive routes', len(X_), 'positives', len(J_all), 'inverse-route share', round(M['pos_inverse_route_share'], 3))

# vt0 rows: no subtraction
rv = np.concatenate([np.load(f)['vrow'] for f in route_files]).astype(np.int64)
rp = np.concatenate([np.load(f)['par'] for f in route_files]).astype(np.int64)
rt = np.concatenate([np.load(f)['tf'] for f in route_files]).astype(np.int64)
u = np.unique(rv * (NP * 64) + rp * 64 + rt)
rv, rp, rt = u // (NP * 64), (u // 64) % NP, u % 64
del u
RF = np.full((NV, NRF), np.nan, np.float32)
a = 0
while a < len(rv):                              # rv is sorted; a block never splits one row's routes
    b = min(len(rv), a + 20_000_000)
    while b < len(rv) and rv[b] == rv[b - 1]:
        b += 1
    blk, ng = aggregate(rv[a:b] - rv[a], route_values(rp[a:b], rt[a:b], 0.0, 0.0, 0.0), int(rv[b - 1] - rv[a] + 1))
    hit = ~np.isnan(blk[:, 0])
    RF[rv[a] + np.flatnonzero(hit)] = blk[hit]
    a = b
no_route = np.isnan(RF[:, 0])
M['vt0_routes'] = int(len(rv))
M['vt0_rows_with_route'] = int((~no_route).sum())
# stage A2 check: distinct parents per row vs vt0's own npar
pp = np.unique(rv * NP + rp)
npar_routes = np.bincount(pp // NP, minlength=NV)
del pp
M['npar_equal_share'] = float((npar_routes == V['npar']).mean())
M['npar_routes_ge_vt0_share'] = float((npar_routes >= V['npar']).mean())
RF[no_route] = np.array([0, 0, 0, 0, 0, -10, 0, 0, 0, 0, 0, 0, 0], np.float32)
log('vt0 rows with a route', M['vt0_rows_with_route'], '/', NV, 'npar equal share', round(M['npar_equal_share'], 4))
del rv, rp, rt

# ---------------------------------------------------------------- v1 features
CLASSES = [b'C', b'c', b'O', b'o', b'N', b'n', b'S', b's', b'P', b'F', b'l', b'r', b'I', b'B', b'@', b'=', b'#', b'(',
           b'[', b'+', b'-', b'H', b'/', b'\\', b'123456789%']
CLASS_NAMES = ['C', 'c_ar', 'O', 'o_ar', 'N', 'n_ar', 'S', 's_ar', 'P', 'F', 'Cl', 'Br', 'I', 'B', 'stereo_at', 'dbl', 'tpl',
               'branch', 'bracket', 'plus', 'minus', 'H', 'ez_fwd', 'ez_back', 'ring']
assert len(CLASS_NAMES) == len(CLASSES)
FEAT1 = [f'tf_{n}' for n in names] + ['ln_npar', 'mass', 'len'] + ['n_' + c for c in CLASS_NAMES]
FEAT = FEAT1 + RF_NAMES
LUT = np.zeros((len(CLASSES), 256), bool)
for k, c in enumerate(CLASSES):
    LUT[k, np.frombuffer(c, np.uint8)] = True


def string_feats(buf, starts, n):
    lens = np.diff(np.append(starts, len(buf)))
    out = np.empty((n, len(CLASSES) + 1), np.float32)
    out[:, 0] = lens
    for k in range(len(CLASSES)):
        out[:, k + 1] = np.add.reduceat(LUT[k][buf].astype(np.int32), starts)
    return out


def build(tfmask, npar, mass, buf, starts, rf):
    n = len(mass)
    X = np.empty((n, len(FEAT)), np.float32)
    tfm = np.asarray(tfmask).astype(np.uint64)
    for t in range(NT):
        X[:, t] = ((tfm >> np.uint64(t)) & np.uint64(1)).astype(np.float32)
    X[:, NT] = np.log(np.maximum(np.asarray(npar, np.float64), 1.0))
    X[:, NT + 1] = mass
    X[:, NT + 2:len(FEAT1)] = string_feats(buf, starts, n)
    X[:, len(FEAT1):] = rf
    return X


def vt_rows(idx):
    off = V['off']
    smi = V['smiles']
    parts, starts, pos = [], [], 0
    for i in idx:
        a, b = int(off[i]), int(off[i + 1])
        parts.append(np.asarray(smi[a:b])); starts.append(pos); pos += b - a
    buf = np.concatenate(parts)
    return build(V['tfmask'][idx], V['npar'][idx], V['mass'][idx], buf, np.array(starts), RF[idx])


def vt_block(a, b):
    off = np.asarray(V['off'][a:b + 1]).astype(np.int64)
    buf = np.asarray(V['smiles'][off[0]:off[-1]])
    return build(V['tfmask'][a:b], V['npar'][a:b], np.asarray(V['mass'][a:b], np.float64), buf, off[:-1] - off[0], RF[a:b])


# ---------------------------------------------------------------- positives (as v1) + their route features
dfp = pd.DataFrame({'j': X_, 'par': P_, 'bit': np.left_shift(np.uint64(1), T_.astype(np.uint64))})
g = dfp.groupby('j')
pos_tfm = g.bit.agg(lambda s: np.bitwise_or.reduce(s.values)).astype(np.uint64)
pos_npar = g.par.nunique()
J = pos_tfm.index.values
assert np.array_equal(J, J_all)
from rdkit.Chem.Descriptors import ExactMolWt  # noqa: E402
pos_smi, pos_mass = [], []
for s in pool.smiles.values[J]:
    m = Chem.MolFromSmiles(str(s))
    pos_smi.append(Chem.MolToSmiles(m) if m is not None else str(s))
    pos_mass.append(ExactMolWt(m) if m is not None else np.nan)
pos_mass = np.array(pos_mass)
ok = np.isfinite(pos_mass)
J, pos_smi, pos_mass = J[ok], [x for x, k in zip(pos_smi, ok) if k], pos_mass[ok]
pos_tfm, pos_npar, RFp = pos_tfm[ok], pos_npar[ok], RFp_all[ok]
enc = [s.encode('ascii', 'replace') for s in pos_smi]
starts = np.cumsum([0] + [len(e) for e in enc[:-1]])
Xp = build(pos_tfm.values, pos_npar.values, pos_mass, np.frombuffer(b''.join(enc), np.uint8), starts, RFp)
NPOS = len(J)
M['positives'] = int(NPOS)
log('positives', NPOS)

offs = V['off']
smp = np.sort(rng.choice(NV, 2000, replace=False))
d = []
for i in smp:
    m = Chem.MolFromSmiles(bytes(V['smiles'][int(offs[i]):int(offs[i + 1])]).decode())
    if m is not None:
        d.append(float(V['mass'][i]) - ExactMolWt(m))
M['vt_mass_minus_exactmolwt'] = [float(np.median(d)), float(np.abs(d).max())]
assert abs(M['vt_mass_minus_exactmolwt'][0]) < 1e-4, 'vt_mass is not ExactMolWt'

# route-feature means, positives vs vt0 (a leak would show as a near-perfect split on one feature)
smp = rng.choice(NV, min(NV, 2_000_000), replace=False)
M['rf_mean_pos'] = dict(zip(RF_NAMES, np.round(np.nanmean(RFp, 0).astype(float), 4).tolist()))
M['rf_mean_vt0'] = dict(zip(RF_NAMES, np.round(np.nanmean(RF[smp], 0).astype(float), 4).tolist()))
from sklearn.metrics import roc_auc_score  # noqa: E402
yy_s = np.r_[np.ones(NPOS), np.zeros(len(smp))]
M['rf_single_auc'] = {n: round(float(roc_auc_score(yy_s, np.r_[RFp[:, k], RF[smp, k]])), 4) for k, n in enumerate(RF_NAMES)}
log('single-feature AUC', M['rf_single_auc'])

# ---------------------------------------------------------------- negatives sample + two halves (v1)
neg = np.sort(rng.choice(NV, min(S_NEG, NV), replace=False))
log('building', len(neg), 'negative rows')
Xn = np.concatenate([vt_rows(neg[i:i + 500_000]) for i in range(0, len(neg), 500_000)])
half_n = rng.random(len(neg)) < 0.5
half_p = rng.random(NPOS) < 0.5
OFFSET = float(np.log(NV / len(neg)))
M['logit_offset'] = OFFSET
params = dict(objective='binary', learning_rate=0.05, num_leaves=127, min_data_in_leaf=100, feature_fraction=0.9,
              bagging_fraction=0.8, bagging_freq=1, max_bin=255, verbose=-1, seed=0,
              num_threads=int(os.environ.get('VTLP_THREADS', os.cpu_count())))
models = []
oof_pos = np.zeros(NPOS); oof_neg = np.zeros(len(neg))
for h in (0, 1):
    trp, trn_ = half_p == bool(h), half_n == bool(h)
    X = np.concatenate([Xp[trp], Xn[trn_]]); y = np.r_[np.ones(trp.sum()), np.zeros(trn_.sum())]
    bst = lgb.train(params, lgb.Dataset(X, y, feature_name=FEAT, free_raw_data=True), num_boost_round=ROUNDS)
    models.append(bst)
    oof_pos[~trp] = bst.predict(Xp[~trp], raw_score=True)
    oof_neg[~trn_] = bst.predict(Xn[~trn_], raw_score=True)
    log('model', h, 'trained on', len(y), 'rows')
    del X, y
yy = np.r_[np.ones(NPOS), np.zeros(len(neg))]
M['oof_auc'] = float(roc_auc_score(yy, np.r_[oof_pos, oof_neg]))
imp = sorted(zip(FEAT, models[0].feature_importance('gain')), key=lambda x: -x[1])[:20]
M['top_gain'] = [[f, round(float(v), 1)] for f, v in imp]
M['G1_no_leak'] = bool(M['oof_auc'] <= 0.995)
M['G2_auc'] = bool(M['oof_auc'] >= 0.9537)
log('OOF AUC', round(M['oof_auc'], 4), 'G1', M['G1_no_leak'], 'G2', M['G2_auc'])
del Xn

# ---------------------------------------------------------------- predict every vt0 row
lp = np.empty(NV, np.float16)
for a in range(0, NV, CHUNK):
    b = min(NV, a + CHUNK)
    X = vt_block(a, b)
    z = 0.5 * (models[0].predict(X, raw_score=True) + models[1].predict(X, raw_score=True))
    lp[a:b] = (z - OFFSET).astype(np.float16)
    if (a // CHUNK) % 5 == 0:
        log('predicted', b, '/', NV)
lp[neg] = (oof_neg - OFFSET).astype(np.float16)
assert np.all(np.isfinite(lp.astype(np.float32)))
np.save(os.path.join(OUT, 'vt_lp_own.npy'), lp)
M['lp_mean_sd'] = [float(lp.astype(np.float32).mean()), float(lp.astype(np.float32).std())]
log('saved vt_lp_own.npy', M['lp_mean_sd'])

# ---------------------------------------------------------------- comparison with vt_lp_e1 (diagnostic only, v1 protocol)
ref = find('vt_lp_e1.npy')
if ref:
    from scipy.stats import spearmanr  # noqa: E402
    E = np.load(ref[0], mmap_mode='r')
    assert len(E) == NV
    s = np.sort(rng.choice(NV, min(NV, 2_000_000), replace=False))
    e, o2 = np.asarray(E[s]).astype(np.float64), lp[s].astype(np.float64)
    M['e1_mean_sd'] = [float(e.mean()), float(e.std())]
    QS = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999]
    M['quantiles'] = QS
    M['e1_quantiles'] = np.round(np.quantile(e, QS), 4).tolist()
    M['own_quantiles'] = np.round(np.quantile(o2, QS), 4).tolist()
    M['corr_e1_pearson'] = float(np.corrcoef(e, o2)[0, 1])
    M['corr_e1_spearman'] = float(spearmanr(e, o2).correlation)
    mass = V['mass']
    win, win_top = [], []
    for c in rng.choice(NV, 300, replace=False):
        t = float(mass[c]); a = int(np.searchsorted(mass, t * (1 - 4.6e-6))); b = int(np.searchsorted(mass, t * (1 + 3e-6)))
        if b - a >= 50:
            ea, oa = np.asarray(E[a:b], np.float64), lp[a:b].astype(np.float64)
            win.append(spearmanr(ea, oa).correlation)
            top_e = set(np.argsort(-ea)[:10].tolist()); top_o = set(np.argsort(-oa)[:10].tolist())
            win_top.append(len(top_e & top_o) / 10.0)
    M['corr_e1_window_spearman_median'] = float(np.nanmedian(win)) if win else None
    M['e1_window_top10_overlap_mean'] = float(np.mean(win_top)) if win_top else None
    M['n_windows'] = len(win)
    M['G3_window_spearman'] = bool(win and M['corr_e1_window_spearman_median'] >= 0.75)
    log('vs vt_lp_e1', {k: M[k] for k in ('corr_e1_pearson', 'corr_e1_spearman', 'corr_e1_window_spearman_median',
                                          'e1_window_top10_overlap_mean')})

    # quantile map onto the published prior's marginal: the D-2026-11-26-01 method, code as in vtlp_qmap.py
    own = lp.astype(np.float32)
    refv = np.asarray(E, np.float32)
    P = np.unique(np.round(np.concatenate([
        np.linspace(0.0, 0.01, 11), np.linspace(0.01, 0.9, 90), np.linspace(0.9, 0.99, 91),
        np.linspace(0.99, 0.999, 91), np.linspace(0.999, 0.9999, 46), np.linspace(0.9999, 1.0, 11)]), 7))
    xo = np.quantile(own, P)
    yr = np.quantile(refv, P)
    xk, inv = np.unique(np.round(xo, 4), return_inverse=True)
    yk = np.maximum.accumulate(np.round(np.bincount(inv, weights=yr) / np.bincount(inv), 4))
    assert np.all(np.diff(xk) > 0) and np.all(np.diff(yk) >= 0)
    json.dump(dict(x=xk.tolist(), y=yk.tolist(), p_grid=P.tolist()), open(os.path.join(OUT, 'qmap.json'), 'w'))
    mq = np.empty_like(own)
    for i in range(0, NV, 4_000_000):
        mq[i:i + 4_000_000] = np.interp(own[i:i + 4_000_000].astype(np.float64), xk, yk).astype(np.float16).astype(np.float32)
    QS2 = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999, 0.9999]
    M['qmap_knots'] = int(len(xk))
    M['qmap_q'] = np.round(np.quantile(mq, QS2), 4).tolist()
    M['qmap_ref_q'] = np.round(np.quantile(refv, QS2), 4).tolist()
    tops = []
    for c in rng.choice(NV, 3000, replace=False):
        t = float(mass[c]); a = int(np.searchsorted(mass, t * (1 - 4.6e-6))); b = int(np.searchsorted(mass, t * (1 + 3e-6)))
        if b - a >= 50:
            tops.append(float(mq[a:b].max()) - float(refv[a:b].max()))
    M['qmap_win_top_shift_s'] = round(0.25 * float(np.median(tops)), 4) if tops else None
    log('qmap', M['qmap_knots'], 'knots; mapped q', M['qmap_q'], 'ref q', M['qmap_ref_q'], 'window-top shift (s units)',
        M['qmap_win_top_shift_s'])
    del own, refv, mq
M['seconds'] = round(time.time() - T0)
json.dump(M, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(M), flush=True)
