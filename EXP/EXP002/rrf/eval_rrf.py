"""expA181 evaluation (D-2026-10-28-02): train the fragment-feature ranker (3 bagging seeds) on
reports/val/rrf/train_chunks and apply it to the eval_mfl panels (H = HOLD-180, N = NPX lib / dbdrop final lists).

Integration (fixed): inside each same-formula group of size >= 2 of the 25-list, order by z(-log rank) + z(model),
the group's slots kept; candidates in the reranker training set are frozen in their slots. Pure-model permutation
(base weight 0) is post-hoc only.

    python EXP/EXP002/rrf/eval_rrf.py
"""
import importlib.util
import json
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]


def _load(name, rel):
    s = importlib.util.spec_from_file_location(name, ROOT / rel); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


F = _load('feats', 'EXP/EXP002/rrf/feats.py')
MFL = _load('eval_mfl', 'EXP/EXP002/mfl/eval_mfl.py')
EV = MFL.EV
OUT = ROOT / 'reports/val/rrf'
SEEDS = (0, 1, 2)
COLS = F.ALL_NAMES + ['n_spec', 'pos_mode']


def panel_feats():
    pp = OUT / 'panels.pkl'
    if pp.exists():
        return pickle.loads(pp.read_bytes())
    cache = pickle.loads((ROOT / 'reports/val/mfl/cache.pkl').read_bytes())
    t0, fc = time.time(), {}
    mols = pd.read_parquet(EV.H_DIR / 'mols.parquet').sort_values('sel_rank').reset_index(drop=True)
    C = pd.read_parquet(EV.H_DIR / 'cands.parquet')
    smi = {(m, k): s for m, k, s in zip(C.mid, C.key, C.smiles)}
    spec = EV.spectra_by(set(mols.ik14), {'enveda-180'})
    for j, x in enumerate(cache['H']):
        if not x:
            continue
        m = mols.mid[j]
        x['smiles'] = [smi.get((m, k)) for k in x['keys']]
        g = spec.get(mols.ik14[j])
        x['sd'] = F.spec_dicts(g) if g is not None else []
    lab = pd.read_csv(ROOT / 'reports/val/npx_contract/val_labels.csv')
    man = pd.read_parquet(ROOT / 'reports/val/npx_contract/query_manifest.parquet')
    t = EV.pds.dataset(str(EV.TRAIN)).to_table(filter=EV.pc.field('ingest_lib') == 'enveda-np-examples').to_pandas().reset_index(drop=True)
    q = {m: t.iloc[g.np_source_row.values] for m, g in man.groupby('molecule_id', sort=False)}
    for which in ('lib', 'dbdrop'):
        sub = pd.read_csv(ROOT / f'reports/val/enveda-exp002-npx-{which}-full/submission.csv', dtype=str, keep_default_na=False)
        for x, m, v in zip(cache[f'N_{which}'], sub.molecule_id, sub.smiles):
            x['smiles'] = v.split(';')[:25]
            x['sd'] = F.spec_dicts(q[m]) if m in q else []
    for panel, xs in cache.items():
        for x in xs:
            if not x:
                continue
            X = F.molecule_feats(x['sd'], [s if isinstance(s, str) else '' for s in x['smiles']], fc)
            x['X'] = X; x['n_spec'] = len(x['sd']); x['pos_mode'] = float(np.mean([s['mode'] > 0 for s in x['sd']])) if x['sd'] else 0.5
            del x['sd']
        print(panel, f'{time.time() - t0:.0f}s', flush=True)
    pp.write_bytes(pickle.dumps(cache))
    return cache


def train(seed, D):
    import lightgbm as lgb
    D = D.sort_values(['mol', 'label'], ascending=[True, False], kind='stable')
    grp = D.groupby('mol', sort=False).size().values
    m = lgb.LGBMRanker(objective='lambdarank', n_estimators=300, learning_rate=0.05, num_leaves=31, min_child_samples=50,
                       subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1)
    m.fit(D[COLS].values, D.label.values, group=grp)
    return m


def oof_check(D):
    """Sanity only: 5-fold-by-molecule top-1 of the ranker vs the frag_v7c default score on the training population."""
    mols = D.mol.unique(); rng = np.random.default_rng(0); f = dict(zip(mols, rng.integers(0, 5, len(mols))))
    D = D.assign(fold=D.mol.map(f)); top1_m, top1_mfl = [], []
    for k in range(5):
        m = train(0, D[D.fold != k]); T = D[D.fold == k].copy(); T['s'] = m.predict(T[COLS].values)
        for _, g in T.groupby('mol', sort=False):
            top1_m.append(g.label.values[np.argmax(g.s.values)]); top1_mfl.append(g.label.values[np.argmax(g.mean_mfl.values)])
    return dict(n=len(top1_m), top1_model=round(float(np.mean(top1_m)), 4), top1_mfl=round(float(np.mean(top1_mfl)), 4),
                random=round(float(D.groupby('mol').size().rdiv(1).mean()), 4))


def order_within(x, s, frozen, wb=1.0):
    n = len(x['keys']); base = -np.log(np.arange(1, n + 1)); order = np.arange(n); groups = {}
    for i, f in enumerate(x['forms']):
        groups.setdefault(f, []).append(i)
    for f, idx in groups.items():
        idx = np.asarray([i for i in idx if not frozen[i]])
        if f is None or len(idx) < 2 or np.isfinite(s[idx]).sum() < 2:
            continue
        sc = wb * MFL.z(base[idx]) + MFL.z(s[idx])
        order[idx] = idx[np.argsort(-sc, kind='stable')]
    return order


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    D = pd.concat([pd.read_parquet(p) for p in sorted((OUT / 'train_chunks').glob('c*.parquet'))], ignore_index=True)
    train_keys = set(D.key)
    print('train rows', len(D), 'mols', D.mol.nunique(), flush=True)
    cache = panel_feats()
    hk = {k for x in cache['H'] if x for k in x['keys'] if k is not None}
    assert not hk & train_keys, 'H candidate in training set'
    res = dict(rule='D-2026-10-28-02', n_train_mols=int(D.mol.nunique()), oof=oof_check(D), seeds={})
    print('oof', res['oof'], flush=True)
    for seed in SEEDS:
        m = train(seed, D); r = {}
        for panel, xs in cache.items():
            b = np.asarray([MFL.rr(np.arange(len(x['keys'])), x) if x else 0.0 for x in xs])
            out = {}
            for tag, wb in (('blend', 1.0), ('pure_posthoc', 0.0)):
                rs = []
                for x in xs:
                    if not x:
                        rs.append(0.0); continue
                    X = F.zq_groups(x['X'], x['forms'])
                    s = m.predict(np.hstack([X, np.full((len(X), 1), x['n_spec']), np.full((len(X), 1), x['pos_mode'])]))
                    s[~np.isfinite(x['X'][:, -1])] = np.nan
                    frozen = np.array([k in train_keys for k in x['keys']])
                    rs.append(MFL.rr(order_within(x, s, frozen, wb), x))
                d = np.asarray(rs) - b
                out[tag] = dict(d=round(float(d.mean()), 4), ci90=EV.ci(d), wins=int((d > 0).sum()), losses=int((d < 0).sum()),
                                top1_w=int(((np.asarray(rs) == 1) & (b < 1)).sum()), top1_l=int(((np.asarray(rs) < 1) & (b == 1)).sum()))
            r[panel] = dict(base=round(float(b.mean()), 4), **out)
        res['seeds'][seed] = r
        print(seed, json.dumps(r), flush=True)
    H = [res['seeds'][s]['H']['blend'] for s in SEEDS]
    nd = float(np.mean([res['seeds'][s]['N_dbdrop']['blend']['d'] for s in SEEDS]))
    per = [h['d'] >= 0.010 and h['ci90'][0] > 0 and h['top1_w'] >= 1.3 * max(h['top1_l'], 1e-9) for h in H]
    res['pass'] = bool(all(per) and nd >= -0.002)
    res['per_seed_pass'] = per; res['n_dbdrop_mean_d'] = round(nd, 4)
    (OUT / 'eval_rrf.json').write_text(json.dumps(res, indent=1))
    print('PASS' if res['pass'] else 'FAIL', per, nd, flush=True)


if __name__ == '__main__':
    main()
