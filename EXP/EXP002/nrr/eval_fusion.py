"""expA177: fusion settings of the public neural rerank (26 Oct frontier 0.467 / 0.468) on our panels, with cached scores.

The 0.467 tier = sanpier's model fused at weight 0.25 with RRF offset 1 (rank 1 can change); romanrozen's 0.468 =
'leader-safe consensus': rank 1 from that fusion, ranks 2-25 re-ordered at neural weight 0.50 (same offset). Panels and
base lists exactly as `eval_nrr.py` (H = HOLD-180 forward-model composite cut to 25; N = NPX lib / dbdrop final lists).
Step 1 scores each panel once per model and caches (candidate keys, truth mask, neural scores) in
reports/val/nrr/cache_<tag>.pkl; step 2 evaluates every fusion in FUSIONS from the cache in seconds.
    python EXP/EXP002/nrr/eval_fusion.py --bundle DIR --ckpt FILE --tag NAME
Writes reports/val/nrr/fusion_<tag>.json.
"""
import argparse
import importlib.util
import json
import pickle
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('ev', ROOT / 'EXP/EXP002/nrr/eval_nrr.py')
EV = importlib.util.module_from_spec(_s); _s.loader.exec_module(EV)
np, pd, torch = EV.np, EV.pd, EV.torch
FHE = EV.FHE
OUT = ROOT / 'reports/val/nrr'
# (name, kind, params): rrf = RRF(w, offset) over the whole list; cons = rank 1 from RRF(w_top, off), ranks 2-25 from RRF(w_mid, off)
FUSIONS = [('base', 'rrf', (0.0, 3.0))]
FUSIONS += [(f'rrf_w{w}_o{o:g}', 'rrf', (w, o)) for o in (3.0, 1.0) for w in (0.1, 0.15, 0.25, 0.4)]
FUSIONS += [(f'cons_t{t}_m{m}_o{o:g}', 'cons', (t, m, o)) for o in (1.0, 3.0) for t in (0.0, 0.25) for m in (0.25, 0.5, 1.0)]


def rrf_scores(n, neural, w, off):
    s = np.where(np.isfinite(neural), neural, -np.inf)
    o = np.argsort(-s, kind='stable'); r = np.empty(n, int); r[o] = np.arange(1, n + 1)
    return 1 / (off + np.arange(1, n + 1)) + w / (off + r)


def order_of(kind, p, n, neural):
    if neural is None or not np.isfinite(neural).any() or (kind == 'rrf' and p[0] == 0):
        return np.arange(n)
    if kind == 'rrf':
        return np.argsort(-rrf_scores(n, neural, p[0], p[1]), kind='stable')
    t, m, off = p
    lead = int(np.argsort(-rrf_scores(n, neural, t, off), kind='stable')[0]) if t > 0 else 0
    rest = [i for i in np.argsort(-rrf_scores(n, neural, m, off), kind='stable') if i != lead]
    return np.asarray([lead] + rest)


def rr(order, keys, truth):
    seen, p = set(), 0
    for i in order:
        k = keys[i] if keys[i] is not None else ('_row', int(i))
        if k in seen:
            continue
        seen.add(k); p += 1
        if p > 25:
            return 0.0
        if truth[i]:
            return 1.0 / p
    return 0.0


def cache_h(score):
    mols = pd.read_parquet(EV.H_DIR / 'mols.parquet').sort_values('sel_rank').reset_index(drop=True)
    C = pd.read_parquet(EV.H_DIR / 'cands.parquet')
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = FHE.load_models(EV.H_DIR, counts)
    lists = FHE.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    spec = EV.spectra_by(set(mols.ik14), {'enveda-180'})
    W = {'ice': 1.0, 'gl': 1.0, 'e1': 1.0}
    out = []
    for j, (L, ik) in enumerate(zip(lists, mols.ik14)):
        if not L['n']:
            out.append(None); continue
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
        g = spec.get(ik)
        neural = score(g, [smis[i] for i in keep]) if g is not None else None
        out.append(dict(keys=[L['keys'][i] for i in keep], truth=np.asarray([L['truth'][i] for i in keep]), neural=neural))
        if (j + 1) % 200 == 0:
            print('H', j + 1, flush=True)
    return out


def cache_n(score, which):
    lab = pd.read_csv(ROOT / 'reports/val/npx_contract/val_labels.csv')
    man = pd.read_parquet(ROOT / 'reports/val/npx_contract/query_manifest.parquet')
    sub = pd.read_csv(ROOT / f'reports/val/enveda-exp002-npx-{which}-full/submission.csv', dtype=str, keep_default_na=False)
    t = EV.pds.dataset(str(EV.TRAIN)).to_table(filter=EV.pc.field('ingest_lib') == 'enveda-np-examples').to_pandas().reset_index(drop=True)
    assert len(t) == len(man) and (t.inchikey14.values[man.np_source_row.values] == man.inchikey14.values).all()
    q = {m: t.iloc[g.np_source_row.values] for m, g in man.groupby('molecule_id', sort=False)}
    truth = dict(zip(lab.molecule_id, lab.metric_key))
    out = []
    for m, v in zip(sub.molecule_id, sub.smiles):
        c = v.split(';')[:25]
        keys = [EV.smiles_to_inchikey14(s) for s in c]
        out.append(dict(keys=keys, truth=np.asarray([k == truth[m] for k in keys]), neural=score(q[m], c) if m in q else None))
    return out


def evaluate(cache):
    res = {}
    for name, kind, p in FUSIONS:
        res[name] = np.asarray([rr(order_of(kind, p, len(x['keys']), x['neural']), x['keys'], x['truth']) if x else 0.0 for x in cache])
    b = res['base']; out = dict(n=len(b), base_mrr=round(float(b.mean()), 4), base_top1=int((b == 1).sum()), fusions={})
    for name, r in res.items():
        if name == 'base':
            continue
        d = r - b
        out['fusions'][name] = dict(d=round(float(d.mean()), 4), ci90=EV.ci(d), top1=int((r == 1).sum()), wins=int((d > 0).sum()), losses=int((d < 0).sum()))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', required=True); ap.add_argument('--ckpt', required=True); ap.add_argument('--tag', required=True)
    a = ap.parse_args()
    torch.set_num_threads(4)
    cp = OUT / f'cache_{a.tag}.pkl'
    if cp.exists():
        caches = pickle.loads(cp.read_bytes())
    else:
        score = EV.Scorer(a.bundle, a.ckpt); t0 = time.time()
        caches = {'H': cache_h(score)}; print('H cached', f'{time.time() - t0:.0f}s', flush=True)
        for w in ('lib', 'dbdrop'):
            caches[f'N_{w}'] = cache_n(score, w); print(f'N_{w} cached', f'{time.time() - t0:.0f}s', flush=True)
        cp.write_bytes(pickle.dumps(caches))
    res = dict(tag=a.tag, ckpt=a.ckpt, panels={k: evaluate(v) for k, v in caches.items()})
    (OUT / f'fusion_{a.tag}.json').write_text(json.dumps(res, indent=1))
    for k, v in res['panels'].items():
        print(k, 'base', v['base_mrr'], {n: (f['d'], f['ci90']) for n, f in v['fusions'].items()})
    print('written', OUT / f'fusion_{a.tag}.json')


if __name__ == '__main__':
    main()
