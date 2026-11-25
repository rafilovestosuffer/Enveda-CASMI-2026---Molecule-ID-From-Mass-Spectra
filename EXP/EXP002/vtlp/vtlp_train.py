"""Stage B of our own virtual-tier prior: train it and write one logit per vt0 row (vt_lp_own.npy, float16).

Replaces ishankarnick/casmi26-vtlp (no training code published; host ruling 753662). Same target as that file's
description: the log-odds that a one-step derivative is a real, reported structure, learned on the pool itself.
  positives  pool structures that are a one-step derivative of ANOTHER pool structure (stage A, vtlp_pos_shard.py):
             transform mask = OR over the (parent, transform) pairs that make them, n_par = number of distinct parents
  negatives  vt0 rows (derivatives not in the pool), with vt0's own vt_tfmask / vt_npar; a seeded random sample
features     45 transform bits, ln(n_par), neutral monoisotopic mass, and character counts of the RDKit canonical SMILES
             (atoms, aromatic atoms, stereo marks, bonds, branches, rings, charges); vt0 strings are RDKit canonical
             (EXP/EXP002/vtregen reproduces all 47,702,392 of them), positives are canonicalised with the same wheel
model        LightGBM, two halves (each model predicts the other half's sampled rows; the rest get the mean logit),
             logit corrected for the negative sampling rate (calibrated to all positives vs all vt0 rows)
Diagnostics (outputs/metrics.json): out-of-fold AUC; per-transform log-odds vs the 0.509 notebook's TF_LOGODDS; if
casmi26-vtlp is attached, Pearson / Spearman with vt_lp_e1.npy overall and inside precursor-mass windows. That file is
read for the comparison only, never as an input to our prior.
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

M = dict(rdkit=rdkit.__version__, lightgbm=lgb.__version__, neg_sample=S_NEG, rounds=ROUNDS)

# ---------------------------------------------------------------- vt0
vdir = os.path.dirname(find('vt_smiles.npy')[0])
names = json.load(open(os.path.join(vdir, 'vt_tf_names.json')))
NT = len(names)
V = {k: np.load(os.path.join(vdir, f'vt_{k}.npy'), mmap_mode='r') for k in ('smiles', 'off', 'mass', 'npar', 'tfmask')}
NV = len(V['off']) - 1
assert len(V['mass']) == NV and len(V['npar']) == NV and len(V['tfmask']) == NV
for k in ('off', 'mass', 'npar', 'tfmask'):     # small columns into RAM once (the SMILES bytes stay memory-mapped)
    V[k] = np.asarray(V[k])
M['vt0_rows'] = int(NV)
M['vt0_mass_min_max'] = [float(V['mass'][0]), float(V['mass'][-1])]   # vt0 is mass-sorted: the product-mass window of its builder
log('vt0', NV, 'rows', {k: str(v.dtype) for k, v in V.items()})

# ---------------------------------------------------------------- features
CLASSES = [b'C', b'c', b'O', b'o', b'N', b'n', b'S', b's', b'P', b'F', b'l', b'r', b'I', b'B', b'@', b'=', b'#', b'(',
           b'[', b'+', b'-', b'H', b'/', b'\\', b'123456789%']
CLASS_NAMES = ['C', 'c_ar', 'O', 'o_ar', 'N', 'n_ar', 'S', 's_ar', 'P', 'F', 'Cl', 'Br', 'I', 'B', 'stereo_at', 'dbl', 'tpl',
               'branch', 'bracket', 'plus', 'minus', 'H', 'ez_fwd', 'ez_back', 'ring']
assert len(CLASS_NAMES) == len(CLASSES)
FEAT = [f'tf_{n}' for n in names] + ['ln_npar', 'mass', 'len'] + ['n_' + c for c in CLASS_NAMES]
LUT = np.zeros((len(CLASSES), 256), bool)
for k, c in enumerate(CLASSES):
    LUT[k, np.frombuffer(c, np.uint8)] = True


def string_feats(buf, starts, n):
    """buf: uint8 bytes of n concatenated SMILES; starts: their start offsets (relative to buf), len n"""
    lens = np.diff(np.append(starts, len(buf)))
    out = np.empty((n, len(CLASSES) + 1), np.float32)
    out[:, 0] = lens
    for k in range(len(CLASSES)):
        out[:, k + 1] = np.add.reduceat(LUT[k][buf].astype(np.int32), starts)
    return out


def build(tfmask, npar, mass, buf, starts):
    n = len(mass)
    X = np.empty((n, len(FEAT)), np.float32)
    tfm = np.asarray(tfmask).astype(np.uint64)
    for t in range(NT):
        X[:, t] = ((tfm >> np.uint64(t)) & np.uint64(1)).astype(np.float32)
    X[:, NT] = np.log(np.maximum(np.asarray(npar, np.float64), 1.0))
    X[:, NT + 1] = mass
    X[:, NT + 2:] = string_feats(buf, starts, n)
    return X


def vt_rows(idx):
    """features of vt0 rows idx (sorted int64 array)"""
    off = V['off']
    smi = V['smiles']
    parts, starts, pos = [], [], 0
    for i in idx:
        a, b = int(off[i]), int(off[i + 1])
        parts.append(np.asarray(smi[a:b])); starts.append(pos); pos += b - a
    buf = np.concatenate(parts)
    return build(V['tfmask'][idx], V['npar'][idx], V['mass'][idx], buf, np.array(starts))


def vt_block(a, b):
    off = np.asarray(V['off'][a:b + 1]).astype(np.int64)
    buf = np.asarray(V['smiles'][off[0]:off[-1]])
    return build(V['tfmask'][a:b], V['npar'][a:b], np.asarray(V['mass'][a:b], np.float64), buf, off[:-1] - off[0])


# ---------------------------------------------------------------- positives (stage A)
pos_files = find('pos*.npz')
pool_h = np.load(find('pool_h.npy')[0])
par = np.concatenate([np.load(f)['par'] for f in pos_files]).astype(np.int64)
tf = np.concatenate([np.load(f)['tf'] for f in pos_files]).astype(np.int64)
ph = np.concatenate([np.load(f)['prod_h'] for f in pos_files])
M['stageA_files'] = len(pos_files)
o = np.argsort(pool_h, kind='stable'); srt = pool_h[o]
p = np.searchsorted(srt, ph); p = np.minimum(p, len(srt) - 1)
assert (srt[p] == ph).all(), 'stage A product hash not in pool_h'
prow = o[p]                                   # first pool row with that canonical SMILES
keep = prow != par
prow, par, tf = prow[keep], par[keep], tf[keep]
dfp = pd.DataFrame({'j': prow, 'par': par, 'bit': np.left_shift(np.uint64(1), tf.astype(np.uint64))})
g = dfp.groupby('j')
pos_tfm = g.bit.agg(lambda s: np.bitwise_or.reduce(s.values)).astype(np.uint64)
pos_npar = g.par.nunique()
J = pos_tfm.index.values
pool = pd.read_parquet(find('pool_meta.parquet')[0], columns=['smiles', 'mass'])
from rdkit.Chem.Descriptors import ExactMolWt  # noqa: E402
pos_smi, pos_mass = [], []
for s in pool.smiles.values[J]:
    m = Chem.MolFromSmiles(str(s))
    pos_smi.append(Chem.MolToSmiles(m) if m is not None else str(s))
    pos_mass.append(ExactMolWt(m) if m is not None else np.nan)
pos_mass = np.array(pos_mass)
ok = np.isfinite(pos_mass)
J, pos_smi, pos_mass = J[ok], [x for x, k in zip(pos_smi, ok) if k], pos_mass[ok]
pos_tfm, pos_npar = pos_tfm[ok], pos_npar[ok]
enc = [s.encode('ascii', 'replace') for s in pos_smi]
starts = np.cumsum([0] + [len(e) for e in enc[:-1]])
Xp = build(pos_tfm.values, pos_npar.values, pos_mass, np.frombuffer(b''.join(enc), np.uint8), starts)
NPOS = len(J)
M.update(pos_records=int(len(prow)), positives=int(NPOS))
log('positives', NPOS, 'from', len(prow), 'records')

# mass definition check: vt_mass vs RDKit exact mass on a sample (positives use the pool's mass column)
smp = np.sort(rng.choice(NV, 2000, replace=False))
offs = np.asarray(V['off'])
d = []
for i in smp:
    s = bytes(V['smiles'][int(offs[i]):int(offs[i + 1])]).decode()
    m = Chem.MolFromSmiles(s)
    if m is not None:
        d.append(float(V['mass'][i]) - ExactMolWt(m))
smp2 = rng.choice(len(pool), 2000, replace=False)
d2 = [float(pool.mass.values[i]) - ExactMolWt(Chem.MolFromSmiles(str(pool.smiles.values[i])))
      for i in smp2 if Chem.MolFromSmiles(str(pool.smiles.values[i])) is not None]
M['vt_mass_minus_exactmolwt'] = [float(np.median(d)), float(np.abs(d).max())]
M['pool_mass_minus_exactmolwt'] = [float(np.median(d2)), float(np.abs(d2).max())]
log('mass checks', M['vt_mass_minus_exactmolwt'], M['pool_mass_minus_exactmolwt'])
# positives use RDKit ExactMolWt, negatives vt_mass: the two must be the same quantity (else mass alone would separate them)
assert abs(M['vt_mass_minus_exactmolwt'][0]) < 1e-4, 'vt_mass is not ExactMolWt'

# ---------------------------------------------------------------- per-transform log-odds vs the notebook's table
TF_NB = [0.3349, 0.012, -0.5537, 1.5497, 0.8356, 0.4212, 0.9076, 1.1692, 0.7372, -2.5843, 0.8339, -0.707, -0.4079, -1.5684,
         -3.6609, -1.2318, -1.8971, -2.153, -1.303, 2.864, 0.7239, 0.5063, 1.513, -1.8454, -0.5629, -2.5182, -0.2552, -1.5874,
         -1.9209, -1.8493, -1.686, -1.3101, 2.9383, 2.6771, 2.7168, 2.4284, 3.7848, 4.179, 4.0729, 4.0958, 3.4503, 4.0102,
         3.9344, 2.7271, 3.4293]
tfj = [json.load(open(f)) for f in find('tf*.json')]
if tfj:
    tot = np.sum([x['products'] for x in tfj], 0).astype(float)
    inp = np.sum([x['in_pool'] for x in tfj], 0).astype(float)
    lo_ours = np.log((inp + 0.5) / (tot - inp + 0.5))
    M['tf_logodds_ours'] = np.round(lo_ours, 4).tolist()
    M['tf_logodds_corr_with_notebook'] = float(np.corrcoef(lo_ours, TF_NB)[0, 1]) if len(lo_ours) == len(TF_NB) else None
    log('per-transform log-odds corr with notebook table', M['tf_logodds_corr_with_notebook'])

# ---------------------------------------------------------------- negatives sample + two halves
neg = np.sort(rng.choice(NV, min(S_NEG, NV), replace=False))
log('building', len(neg), 'negative rows')
Xn = np.concatenate([vt_rows(neg[i:i + 500_000]) for i in range(0, len(neg), 500_000)])
half_n = rng.random(len(neg)) < 0.5
half_p = rng.random(NPOS) < 0.5
OFFSET = float(np.log(NV / len(neg)))     # odds_model = odds_true * NV / S
M['logit_offset'] = OFFSET
params = dict(objective='binary', learning_rate=0.05, num_leaves=127, min_data_in_leaf=100, feature_fraction=0.9,
              bagging_fraction=0.8, bagging_freq=1, max_bin=255, verbose=-1, seed=0, num_threads=os.cpu_count())
models = []
from sklearn.metrics import roc_auc_score  # noqa: E402
oof_pos = np.zeros(NPOS); oof_neg = np.zeros(len(neg))
for h in (0, 1):
    trp, trn = half_p == bool(h), half_n == bool(h)
    X = np.concatenate([Xp[trp], Xn[trn]]); y = np.r_[np.ones(trp.sum()), np.zeros(trn.sum())]
    bst = lgb.train(params, lgb.Dataset(X, y, feature_name=FEAT, free_raw_data=True), num_boost_round=ROUNDS)
    models.append(bst)
    oof_pos[~trp] = bst.predict(Xp[~trp], raw_score=True)
    oof_neg[~trn] = bst.predict(Xn[~trn], raw_score=True)
    log('model', h, 'trained on', len(y), 'rows')
yy = np.r_[np.ones(NPOS), np.zeros(len(neg))]
M['oof_auc'] = float(roc_auc_score(yy, np.r_[oof_pos, oof_neg]))
imp = sorted(zip(FEAT, models[0].feature_importance('gain')), key=lambda x: -x[1])[:15]
M['top_gain'] = [[f, round(float(v), 1)] for f, v in imp]
log('OOF AUC', round(M['oof_auc'], 4))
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
lp[neg] = (oof_neg - OFFSET).astype(np.float16)   # sampled rows: the model that did not see them
np.save(os.path.join(OUT, 'vt_lp_own.npy'), lp)
M['lp_mean_sd'] = [float(lp.astype(np.float32).mean()), float(lp.astype(np.float32).std())]
log('saved vt_lp_own.npy', M['lp_mean_sd'])

# ---------------------------------------------------------------- comparison with vt_lp_e1 (diagnostic only)
ref = find('vt_lp_e1.npy')
if ref:
    from scipy.stats import spearmanr  # noqa: E402
    E = np.load(ref[0], mmap_mode='r')
    assert len(E) == NV
    s = np.sort(rng.choice(NV, 2_000_000, replace=False))
    e, o2 = np.asarray(E[s]).astype(np.float64), lp[s].astype(np.float64)
    M['e1_mean_sd'] = [float(e.mean()), float(e.std())]
    QS = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999]
    M['quantiles'] = QS
    M['e1_quantiles'] = np.round(np.quantile(e, QS), 4).tolist()
    M['own_quantiles'] = np.round(np.quantile(o2, QS), 4).tolist()
    M['corr_e1_pearson'] = float(np.corrcoef(e, o2)[0, 1])
    M['corr_e1_spearman'] = float(spearmanr(e, o2).correlation)
    mass = np.asarray(V['mass'])
    win = []
    for c in rng.choice(NV, 300, replace=False):
        t = float(mass[c]); a = int(np.searchsorted(mass, t * (1 - 4.6e-6))); b = int(np.searchsorted(mass, t * (1 + 3e-6)))
        if b - a >= 50:
            win.append(spearmanr(np.asarray(E[a:b], np.float64), lp[a:b].astype(np.float64)).correlation)
    M['corr_e1_window_spearman_median'] = float(np.nanmedian(win)) if win else None
    M['n_windows'] = len(win)
    log('vs vt_lp_e1', {k: M[k] for k in ('corr_e1_pearson', 'corr_e1_spearman', 'corr_e1_window_spearman_median')})
M['seconds'] = round(time.time() - T0)
json.dump(M, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(M), flush=True)
