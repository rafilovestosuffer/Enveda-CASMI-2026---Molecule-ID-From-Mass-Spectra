"""expA178: MetFrag-lite (v7c, child-027's fragment scorer) as a same-formula isomer re-ranker for EVERY molecule
(D-2026-10-26-08). The lineage uses it only for molecules without forward-model scores (FragGap); top teams report that
structure-aware evidence for same-formula isomers is where their gains came from (743254).

Panels as EXP/EXP002/nrr/eval_nrr.py: H = HOLD-180 (forward-model composite order cut to 25, leak-free), N = NPX lib /
dbdrop final lists. Integration = what a child would ship on the final list: inside each same-formula group of the 25,
order by z(-log rank) + a z(MFL) (slots of the group kept, like gl_fuse.rerank_multi); other molecules untouched.
Fragment scores cached in reports/val/mfl/cache.pkl.
    python EXP/EXP002/mfl/eval_mfl.py
"""
import importlib.util
import json
import pickle
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('ev', ROOT / 'EXP/EXP002/nrr/eval_nrr.py')
EV = importlib.util.module_from_spec(_s); _s.loader.exec_module(EV)
np, pd = EV.np, EV.pd
FHE = EV.FHE
_s = importlib.util.spec_from_file_location('frag_v7c', ROOT / 'EXP/EXP002/mfl/frag_v7c.py')
FR = importlib.util.module_from_spec(_s); _s.loader.exec_module(FR)
from rdkit import Chem
from rdkit.Chem.rdMolDescriptors import CalcMolFormula
OUT = ROOT / 'reports/val/mfl'
A = [0.5, 1.0, 2.0]


def spec_dicts(g):
    out = []
    for r in g.itertuples(index=False):
        mz = np.asarray(r.ms2_mzs, np.float64); it = np.asarray(r.ms2_normalized_intensities, np.float64)
        if not len(mz) or not np.isfinite(it).any() or it.max() <= 0:
            continue
        out.append(dict(mz=mz, it=it / it.max(), adduct=r.adduct, prec=float(r.precursor_mz),
                        mode=1 if str(r.ionization_mode).lower().startswith('pos') else -1))
    return out


def formula(s, fc):
    if s not in fc:
        m = Chem.MolFromSmiles(s)
        fc[s] = CalcMolFormula(m) if m is not None else None
    return fc[s]


def build_cache():
    cache, fcache, fc, t0 = {}, {}, {}, time.time()
    mols = pd.read_parquet(EV.H_DIR / 'mols.parquet').sort_values('sel_rank').reset_index(drop=True)
    C = pd.read_parquet(EV.H_DIR / 'cands.parquet')
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = FHE.load_models(EV.H_DIR, counts)
    lists = FHE.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    spec = EV.spectra_by(set(mols.ik14), {'enveda-180'})
    W = {'ice': 1.0, 'gl': 1.0, 'e1': 1.0}
    H = []
    for j, (L, ik, pol) in enumerate(zip(lists, mols.ik14, mols.polarity)):
        if not L['n']:
            H.append(None); continue
        o = FHE.order_cross(L['base'], [(L['mv'][k], w) for k, w in W.items() if k in L['mv']])
        smis = C[(C.mid == L['mid']) & (C.rank_prod < FHE.TOPK)].sort_values('rank_prod').smiles.tolist()
        keep, seen = [], set()
        for i in o:
            k = L['keys'][i] if L['keys'][i] is not None else ('_row', i)
            if k in seen:
                continue
            seen.add(k); keep.append(i)
            if len(keep) == 25:
                break
        c = [smis[i] for i in keep]
        g = spec.get(ik)
        sd = spec_dicts(g) if g is not None else []
        sc = FR.score_molecule(sd, c, cache=fcache) if sd else [None] * len(c)
        H.append(dict(keys=[L['keys'][i] for i in keep], truth=np.asarray([L['truth'][i] for i in keep]),
                      forms=[formula(s, fc) for s in c], mfl=np.asarray([np.nan if v is None else v for v in sc], float), pol=pol))
        if (j + 1) % 200 == 0:
            print('H', j + 1, f'{time.time() - t0:.0f}s', flush=True)
    cache['H'] = H
    lab = pd.read_csv(ROOT / 'reports/val/npx_contract/val_labels.csv')
    man = pd.read_parquet(ROOT / 'reports/val/npx_contract/query_manifest.parquet')
    t = EV.pds.dataset(str(EV.TRAIN)).to_table(filter=EV.pc.field('ingest_lib') == 'enveda-np-examples').to_pandas().reset_index(drop=True)
    assert len(t) == len(man) and (t.inchikey14.values[man.np_source_row.values] == man.inchikey14.values).all()
    q = {m: t.iloc[g.np_source_row.values] for m, g in man.groupby('molecule_id', sort=False)}
    truth = dict(zip(lab.molecule_id, lab.metric_key))
    for which in ('lib', 'dbdrop'):
        sub = pd.read_csv(ROOT / f'reports/val/enveda-exp002-npx-{which}-full/submission.csv', dtype=str, keep_default_na=False)
        N = []
        for m, v in zip(sub.molecule_id, sub.smiles):
            c = v.split(';')[:25]
            keys = [EV.smiles_to_inchikey14(s) for s in c]
            sd = spec_dicts(q[m]) if m in q else []
            sc = FR.score_molecule(sd, c, cache=fcache) if sd else [None] * len(c)
            pol = 'pos' if all(x['mode'] > 0 for x in sd) else ('neg' if all(x['mode'] < 0 for x in sd) else 'mixed')
            N.append(dict(keys=keys, truth=np.asarray([k == truth[m] for k in keys]), forms=[formula(s, fc) for s in c],
                          mfl=np.asarray([np.nan if v is None else v for v in sc], float), pol=pol))
        cache[f'N_{which}'] = N
        print(f'N_{which}', f'{time.time() - t0:.0f}s', flush=True)
    return cache


def z(v):
    ok = np.isfinite(v)
    if ok.sum() < 2:
        return np.zeros(len(v))
    sd = v[ok].std()
    out = np.zeros(len(v))
    if sd > 0:
        out[ok] = (v[ok] - v[ok].mean()) / sd
    return out


def order_within(x, a):
    n = len(x['keys']); base = -np.log(np.arange(1, n + 1)); order = np.arange(n)
    groups = {}
    for i, f in enumerate(x['forms']):
        groups.setdefault(f, []).append(i)
    for f, idx in groups.items():
        idx = np.asarray(idx)
        if f is None or len(idx) < 2 or np.isfinite(x['mfl'][idx]).sum() < 2:
            continue
        s = z(base[idx]) + a * z(x['mfl'][idx])
        order[idx] = idx[np.argsort(-s, kind='stable')]
    return order


def rr(order, x):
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


def evaluate(cache):
    res = {}
    for panel, xs in cache.items():
        b = np.asarray([rr(np.arange(len(x['keys'])), x) if x else 0.0 for x in xs])
        pols = np.asarray([x['pol'] if x else '' for x in xs])
        out = dict(n=len(b), base_mrr=round(float(b.mean()), 4), base_top1=int((b == 1).sum()), by_a={})
        for a in A:
            r = np.asarray([rr(order_within(x, a), x) if x else 0.0 for x in xs]); d = r - b
            out['by_a'][str(a)] = dict(d=round(float(d.mean()), 4), ci90=EV.ci(d), top1=int((r == 1).sum()), wins=int((d > 0).sum()),
                                       losses=int((d < 0).sum()), by_pol={p: round(float(d[pols == p].mean()), 4) for p in ('pos', 'neg', 'mixed') if (pols == p).any()})
        res[panel] = out
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cp = OUT / 'cache.pkl'
    cache = pickle.loads(cp.read_bytes()) if cp.exists() else build_cache()
    if not cp.exists():
        cp.write_bytes(pickle.dumps(cache))
    res = evaluate(cache)
    (OUT / 'eval_mfl.json').write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, 'base', v['base_mrr'], {a: (x['d'], x['ci90'], x['wins'], x['losses'], x['by_pol']) for a, x in v['by_a'].items()}, flush=True)


if __name__ == '__main__':
    main()
