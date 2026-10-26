"""expA179 (D-2026-10-26-10): is there real headroom in LEARNED evidence fusion for same-formula isomers?

HOLD-180 (1,200 leak-free enveda-180-only molecules), the same 25-candidate lists as eval_mfl / eval_fusion (forward-model
composite z(prod)+z(ICE)+z(GL)+z(E1) cut to 25). Per candidate: prod, fz, lsid, lpmid, lpatent, npbits, part, ICE, GL, E1,
MetFrag-lite (reports/val/mfl/cache.pkl), neural E16 (reports/val/nrr/cache_own_E16.pkl), plus per-list z-scores, ranks,
same-formula group size and the composite score itself. LightGBM lambdarank, fixed defaults, 5-fold GroupKFold by
molecule; MRR@25 of the out-of-fold order vs the composite order (paired bootstrap). Feature sets: P (pipeline evidence
only: prod..E1 + composite), P+M (+ MetFrag-lite), P+M+N (+ neural). Rule (fixed before running): real headroom iff the
best set gains >= +0.02 with CI90 low > 0; otherwise the composite already fuses the evidence near the ceiling.
    python EXP/EXP002/mfl/learned_fusion.py
"""
import importlib.util
import json
import pickle
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('ev', ROOT / 'EXP/EXP002/nrr/eval_nrr.py')
EV = importlib.util.module_from_spec(_s); _s.loader.exec_module(EV)
np, pd = EV.np, EV.pd
FHE = EV.FHE
import lightgbm as lgb
from sklearn.model_selection import GroupKFold

COLS = ['prod', 'fz', 'lsid', 'lpmid', 'lpatent', 'npbits', 'part']


def zs(v):
    v = np.asarray(v, float); ok = np.isfinite(v); out = np.zeros(len(v))
    if ok.sum() >= 2 and v[ok].std() > 0:
        out[ok] = (v[ok] - v[ok].mean()) / v[ok].std()
    return out


def build():
    mols = pd.read_parquet(EV.H_DIR / 'mols.parquet').sort_values('sel_rank').reset_index(drop=True)
    C = pd.read_parquet(EV.H_DIR / 'cands.parquet')
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = FHE.load_models(EV.H_DIR, counts)
    lists = FHE.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    mfl = pickle.loads((ROOT / 'reports/val/mfl/cache.pkl').read_bytes())['H']
    neu = pickle.loads((ROOT / 'reports/val/nrr/cache_own_E16.pkl').read_bytes())['H']
    W = {'ice': 1.0, 'gl': 1.0, 'e1': 1.0}
    rows = []
    for j, L in enumerate(lists):
        if not L['n'] or mfl[j] is None:
            continue
        g = C[(C.mid == L['mid']) & (C.rank_prod < FHE.TOPK)].sort_values('rank_prod').reset_index(drop=True)
        comp = EV.np.zeros(L['n']) + FHE.zs(L['base'])
        for k, w in W.items():
            if k in L['mv']:
                comp = comp + w * FHE.zs(L['mv'][k])
        o = np.argsort(-comp, kind='stable')
        keep, seen = [], set()
        for i in o:
            k = L['keys'][i] if L['keys'][i] is not None else ('_row', i)
            if k in seen:
                continue
            seen.add(k); keep.append(i)
            if len(keep) == 25:
                break
        assert [L['keys'][i] for i in keep] == mfl[j]['keys'] == (neu[j]['keys'] if neu[j] else mfl[j]['keys'])
        d = g.iloc[keep].reset_index(drop=True)
        f = pd.DataFrame({c: d[c].astype(float).values for c in COLS})
        for k in ('ice', 'gl', 'e1'):
            f[k] = L['mv'][k][keep] if k in L['mv'] else np.nan
        f['comp'] = comp[keep]; f['mfl'] = mfl[j]['mfl']
        f['neural'] = neu[j]['neural'] if (neu[j] and neu[j]['neural'] is not None) else np.nan
        for c in COLS + ['ice', 'gl', 'e1', 'comp', 'mfl', 'neural']:
            f[c + '_z'] = zs(f[c].values)
        f['pos'] = np.arange(len(keep)); forms = [L['forms'][i] for i in keep]
        f['grp'] = [forms.count(x) for x in forms]
        f['truth'] = [bool(L['truth'][i]) for i in keep]; f['key'] = [L['keys'][i] for i in keep]; f['mol'] = j
        rows.append(f)
    return pd.concat(rows, ignore_index=True)


def mrr(df, score):
    out = []
    for _, g in df.groupby('mol', sort=False):
        o = np.argsort(-g[score].values, kind='stable'); seen, p, r = set(), 0, 0.0
        for i in o:
            k = g['key'].values[i]
            if k in seen:
                continue
            seen.add(k); p += 1
            if g['truth'].values[i]:
                r = 1.0 / p; break
        out.append(r)
    return np.asarray(out)


def main():
    df = build()
    base = ['prod', 'fz', 'lsid', 'lpmid', 'lpatent', 'npbits', 'part', 'ice', 'gl', 'e1', 'comp']
    sets = {'P': base, 'P+M': base + ['mfl'], 'P+M+N': base + ['mfl', 'neural']}
    sets = {k: v + [c + '_z' for c in v] + ['pos', 'grp'] for k, v in sets.items()}
    df['comp_order'] = -df['pos'].astype(float)
    b = mrr(df, 'comp_order'); res = dict(n=int(df.mol.nunique()), base_mrr=round(float(b.mean()), 4), sets={})
    gkf = GroupKFold(n_splits=5)
    for name, cols in sets.items():
        oof = np.zeros(len(df))
        for tr, te in gkf.split(df, groups=df.mol):
            a, t = df.iloc[tr], df.iloc[te]
            m = lgb.LGBMRanker(objective='lambdarank', n_estimators=300, learning_rate=0.05, num_leaves=15, min_child_samples=20,
                               subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1)
            m.fit(a[cols], a['truth'].astype(int), group=a.groupby('mol', sort=False).size().values)
            oof[te] = m.predict(t[cols])
        df['oof_' + name] = oof
        r = mrr(df, 'oof_' + name); d = r - b
        res['sets'][name] = dict(mrr=round(float(r.mean()), 4), d=round(float(d.mean()), 4), ci90=EV.ci(d), wins=int((d > 0).sum()), losses=int((d < 0).sum()))
        print(name, res['sets'][name], flush=True)
    out = ROOT / 'reports/val/mfl/learned_fusion.json'; out.write_text(json.dumps(res, indent=1)); print('base', res['base_mrr'], 'written', out)


if __name__ == '__main__':
    main()
