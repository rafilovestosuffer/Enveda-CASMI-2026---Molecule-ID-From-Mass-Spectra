"""expA181 evaluation on a Kaggle CPU kernel (D-2026-10-28-02); same logic as EXP/EXP002/rrf/eval_rrf.py, self-contained.

Inputs (dataset rafiurrahman01/enveda-exp181-rrf-inputs): train.parquet (built by EXP/EXP002/rrf/build_train.py),
panels.pkl (eval_mfl panels H / N_lib / N_dbdrop with fragment features from EXP/EXP002/rrf/feats.py).
Output: /kaggle/working/eval_rrf.json
"""
import glob
import json
import pickle
import time

import lightgbm as lgb
import numpy as np
import pandas as pd

IN = sorted(glob.glob('/kaggle/input/**/panels.pkl', recursive=True))[0].rsplit('/', 1)[0]
SEEDS = (0, 1, 2)
SPEC_NAMES = ['e0', 'e1', 'e2', 'sq_e1', 'sq_e2', 'e2_t10', 'sq_e2_t10', 'e2_dh0', 'top5', 'top10', 'nfrac',
              'max_unexpl', 'mfl']
STRUCT_NAMES = ['log_nfrag', 'n_heavy', 'n_bonds', 'rings', 'arom_rings', 'rot_bonds', 'fsp3', 'tpsa', 'logp',
                'ring_het', 'hbd', 'hba']
FEAT_NAMES = [f'{a}_{n}' for n in SPEC_NAMES for a in ('mean', 'max')] + STRUCT_NAMES
NS = 2 * len(SPEC_NAMES)
ALL_NAMES = FEAT_NAMES + [f'z_{n}' for n in FEAT_NAMES[:NS]]
COLS = ALL_NAMES + ['n_spec', 'pos_mode']


def zq(X):  # = feats.zq
    S = X[:, :NS]
    mu = np.nanmean(S, 0) if len(S) else S
    sd = np.nanstd(S, 0) if len(S) else S
    with np.errstate(invalid='ignore', divide='ignore'):
        Z = np.where(sd > 0, (S - mu) / sd, 0.0)
    return np.hstack([X, Z])


def zq_groups(X, forms):  # = feats.zq_groups
    out = np.full((len(X), X.shape[1] + NS), np.nan); groups = {}
    for i, f in enumerate(forms):
        groups.setdefault(f, []).append(i)
    for idx in groups.values():
        idx = np.asarray(idx); out[idx] = zq(X[idx])
    return out


def z(v):  # = eval_mfl.z
    ok = np.isfinite(v)
    if ok.sum() < 2:
        return np.zeros(len(v))
    sd = v[ok].std(); out = np.zeros(len(v))
    if sd > 0:
        out[ok] = (v[ok] - v[ok].mean()) / sd
    return out


def rr(order, x):  # = eval_mfl.rr
    seen, p = set(), 0
    for i in order:
        k = x['keys'][i] if x['keys'][i] is not None else ('_row', int(i))
        if k in seen:
            continue
        seen.add(k); p += 1
        if p > 25:
            return 0.0
        if x['truth'][i]:
            return 1.0 / p
    return 0.0


def ci(d, B=2000, seed=0):  # = eval_nrr.ci
    rng = np.random.default_rng(seed); n = len(d)
    m = np.array([d[rng.integers(0, n, n)].mean() for _ in range(B)])
    return [round(float(np.quantile(m, .05)), 4), round(float(np.quantile(m, .95)), 4)]


def train(seed, D):
    D = D.sort_values(['mol', 'label'], ascending=[True, False], kind='stable')
    grp = D.groupby('mol', sort=False).size().values
    m = lgb.LGBMRanker(objective='lambdarank', n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=50,
                       subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1)
    m.fit(D[COLS].values, D.label.values, group=grp)
    return m


def oof_check(D):
    mols = D.mol.unique(); rng = np.random.default_rng(0); f = dict(zip(mols, rng.integers(0, 5, len(mols))))
    D = D.assign(fold=D.mol.map(f)); t_m, t_f = [], []
    for k in range(5):
        m = train(0, D[D.fold != k]); T = D[D.fold == k].copy(); T['s'] = m.predict(T[COLS].values)
        for _, g in T.groupby('mol', sort=False):
            t_m.append(g.label.values[np.argmax(g.s.values)]); t_f.append(g.label.values[np.argmax(g.mean_mfl.values)])
    return dict(n=len(t_m), top1_model=round(float(np.mean(t_m)), 4), top1_mfl=round(float(np.mean(t_f)), 4),
                random=round(float(D.groupby('mol').size().rdiv(1).mean()), 4))


def order_within(x, s, frozen, wb=1.0):
    n = len(x['keys']); base = -np.log(np.arange(1, n + 1)); order = np.arange(n); groups = {}
    for i, f in enumerate(x['forms']):
        groups.setdefault(f, []).append(i)
    for f, idx in groups.items():
        idx = np.asarray([i for i in idx if not frozen[i]])
        if f is None or len(idx) < 2 or np.isfinite(s[idx]).sum() < 2:
            continue
        sc = wb * z(base[idx]) + z(s[idx])
        order[idx] = idx[np.argsort(-sc, kind='stable')]
    return order


def main():
    t0 = time.time()
    D = pd.read_parquet(f'{IN}/train.parquet'); train_keys = set(D.key)
    cache = pickle.load(open(f'{IN}/panels.pkl', 'rb'))
    print('train rows', len(D), 'mols', D.mol.nunique(), flush=True)
    hk = {k for x in cache['H'] if x for k in x['keys'] if k is not None}
    assert not hk & train_keys, 'H candidate in training set'
    res = dict(rule='D-2026-10-28-02', n_train_mols=int(D.mol.nunique()), oof=oof_check(D), seeds={})
    print('oof', res['oof'], f'{time.time() - t0:.0f}s', flush=True)
    for seed in SEEDS:
        m = train(seed, D); r = {}
        for panel, xs in cache.items():
            b = np.asarray([rr(np.arange(len(x['keys'])), x) if x else 0.0 for x in xs]); out = {}
            for tag, wb in (('blend', 1.0), ('pure_posthoc', 0.0)):
                rs = []
                for x in xs:
                    if not x:
                        rs.append(0.0); continue
                    X = zq_groups(x['X'], x['forms'])
                    s = m.predict(np.hstack([X, np.full((len(X), 1), x['n_spec']), np.full((len(X), 1), x['pos_mode'])]))
                    s[~np.isfinite(x['X'][:, -1])] = np.nan
                    frozen = np.array([k in train_keys for k in x['keys']])
                    rs.append(rr(order_within(x, s, frozen, wb), x))
                rs = np.asarray(rs); d = rs - b
                out[tag] = dict(d=round(float(d.mean()), 4), ci90=ci(d), wins=int((d > 0).sum()), losses=int((d < 0).sum()),
                                top1_w=int(((rs == 1) & (b < 1)).sum()), top1_l=int(((rs < 1) & (b == 1)).sum()),
                                n_frozen=int(sum(k in train_keys for x in xs if x for k in x['keys'])))
            r[panel] = dict(base=round(float(b.mean()), 4), **out)
        res['seeds'][seed] = r
        print(seed, json.dumps(r), f'{time.time() - t0:.0f}s', flush=True)
    H = [res['seeds'][s]['H']['blend'] for s in SEEDS]
    nd = float(np.mean([res['seeds'][s]['N_dbdrop']['blend']['d'] for s in SEEDS]))
    per = [h['d'] >= 0.010 and h['ci90'][0] > 0 and h['top1_w'] >= 1.3 * max(h['top1_l'], 1e-9) for h in H]
    res['pass'] = bool(all(per) and nd >= -0.002); res['per_seed_pass'] = per; res['n_dbdrop_mean_d'] = round(nd, 4)
    json.dump(res, open('/kaggle/working/eval_rrf.json', 'w'), indent=1)
    print('PASS' if res['pass'] else 'FAIL', per, nd, flush=True)


if __name__ == '__main__':
    main()
