"""Quantile map of our own tier prior (vt_lp_own.npy, stage B) onto the scale the tier's merge margins were set on.

Why (26 Nov): child-117 / child-118 mapped our logit with a moment-matched affine (a 2.006, b 7.233). The tier score is
z(f.z) + 0.25 * prior and is compared with the pipeline answer's z(f.z) + c (c1 1.5 for rank 1), so the prior's UPPER TAIL
decides how often a tier structure takes rank 1. After the affine our tail was far heavier than the published prior's
(q0.99 +1.51 vs +0.12, q0.999 +5.59 vs +2.38), and child-118 read 0.445 against child-116's 0.513.

This job builds a monotone piecewise-linear map x -> y with knots (own quantile, published-prior quantile) at the same
probabilities, dense in the upper tail. Our ordering of rows is unchanged; only the marginal distribution is matched.
The knots go into the child notebook as constants (no third-party file is read at scoring time).

Outputs: outputs/qmap.json (knots), outputs/metrics.json (mapped vs reference quantiles; window diagnostics: per random
precursor window, the largest prior and the 10th largest prior under the reference, the affine map and the quantile map).
"""
import glob
import json
import os
import time

import numpy as np

T0 = time.time()
INP = os.environ.get('KAGGLE_INPUT', '/kaggle/input')
OUT = os.environ.get('OUT_DIR', '/kaggle/working/outputs')
os.makedirs(OUT, exist_ok=True)
A_AFF, B_AFF = 2.00577755567526, 7.233194821769319     # child-117's affine (for the diagnostic only)
CHUNK = 4_000_000
rng = np.random.default_rng(0)


def find(pat):
    r = sorted(glob.glob(os.path.join(INP, '**', pat), recursive=True))
    assert r, pat
    return r[0]


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


own = np.asarray(np.load(find('vt_lp_own.npy'), mmap_mode='r'), np.float32)
ref = np.asarray(np.load(find('vt_lp_e1.npy'), mmap_mode='r'), np.float32)
mass = np.asarray(np.load(find('vt_mass.npy'), mmap_mode='r'))
assert len(own) == len(ref) == len(mass), (len(own), len(ref), len(mass))
assert np.all(np.isfinite(own)) and np.all(np.isfinite(ref))
log('rows', len(own))

P = np.unique(np.round(np.concatenate([
    np.linspace(0.0, 0.01, 11), np.linspace(0.01, 0.9, 90), np.linspace(0.9, 0.99, 91),
    np.linspace(0.99, 0.999, 91), np.linspace(0.999, 0.9999, 46), np.linspace(0.9999, 1.0, 11)]), 7))
xo = np.quantile(own, P)
yr = np.quantile(ref, P)
log('quantiles', len(P))
# strictly increasing knots: equal own quantiles (float16 ties) share one knot at the mean reference value
xk, inv = np.unique(np.round(xo, 4), return_inverse=True)
yk = np.maximum.accumulate(np.round(np.bincount(inv, weights=yr) / np.bincount(inv), 4))
assert np.all(np.diff(xk) > 0) and np.all(np.diff(yk) >= 0)
log('knots', len(xk))


def qmap(v):
    return np.interp(v.astype(np.float64), xk, yk).astype(np.float16).astype(np.float32)


def aff(v):
    return (A_AFF * v + B_AFF).astype(np.float16).astype(np.float32)


mq = np.empty_like(own)
for i in range(0, len(own), CHUNK):
    mq[i:i + CHUNK] = qmap(own[i:i + CHUNK])
ma = aff(own)
QS = [0.01, 0.1, 0.25, 0.5, 0.75, 0.9, 0.99, 0.999, 0.9999]
M = dict(rows=int(len(own)), knots=int(len(xk)), quantiles=QS,
         ref_q=np.round(np.quantile(ref, QS), 4).tolist(),
         own_q=np.round(np.quantile(own, QS), 4).tolist(),
         affine_q=np.round(np.quantile(ma, QS), 4).tolist(),
         qmap_q=np.round(np.quantile(mq, QS), 4).tolist(),
         ref_mean_sd=[float(ref.mean()), float(ref.std())],
         affine_mean_sd=[float(ma.mean()), float(ma.std())],
         qmap_mean_sd=[float(mq.mean()), float(mq.std())])
s = rng.choice(len(own), min(2_000_000, len(own)), replace=False)
M['spearman_own_qmap_sample'] = float(np.corrcoef(np.argsort(np.argsort(own[s])), np.argsort(np.argsort(mq[s])))[0, 1])
log('quantiles mapped', M['qmap_q'], 'ref', M['ref_q'])

# window diagnostic: random precursor windows (-3 .. +4.6 ppm around a random tier mass, the tier's own window)
W = {k: [] for k in ('ref_max', 'aff_max', 'q_max', 'ref_10', 'aff_10', 'q_10', 'n')}
for c in rng.choice(len(own), 3000, replace=False):
    t = float(mass[c]); a = int(np.searchsorted(mass, t * (1 - 4.6e-6))); b = int(np.searchsorted(mass, t * (1 + 3e-6)))
    if b - a < 50:
        continue
    for k, v in (('ref', ref), ('aff', ma), ('q', mq)):
        x = np.sort(v[a:b])[::-1]
        W[f'{k}_max'].append(float(x[0])); W[f'{k}_10'].append(float(x[9]))
    W['n'].append(b - a)
M['windows'] = len(W['n'])
M['window_n_median'] = float(np.median(W['n']))
for k in ('ref_max', 'aff_max', 'q_max', 'ref_10', 'aff_10', 'q_10'):
    M[f'win_{k}_median'] = round(float(np.median(W[k])), 4)
    M[f'win_{k}_q90'] = round(float(np.quantile(W[k], 0.9)), 4)
# in tier-score units (W_LP 0.25): how far the affine map moved the window top above the reference
M['win_top_shift_affine_s'] = round(0.25 * float(np.median(np.asarray(W['aff_max']) - np.asarray(W['ref_max']))), 4)
M['win_top_shift_qmap_s'] = round(0.25 * float(np.median(np.asarray(W['q_max']) - np.asarray(W['ref_max']))), 4)
M['seconds'] = round(time.time() - T0)
json.dump(dict(x=xk.tolist(), y=yk.tolist(), p_grid=P.tolist()), open(os.path.join(OUT, 'qmap.json'), 'w'))
json.dump(M, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(M), flush=True)
