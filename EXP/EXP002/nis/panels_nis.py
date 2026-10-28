"""expA184 panel inputs (D-2026-10-28-05; plan reports/NEURAL_ISOMER_PLAN_2026-10-28.md sec. 4, 6).

What: dumps H (HOLD-180, 1,200 molecules, forward-model composite order cut to 25 unique keys, exactly eval_mfl's
build_cache H loop without the scoring) and N_lib / N_dbdrop (NPX final 25-lists, eval_mfl's N loop): candidate SMILES,
keys, formulas, truth, polarity, base order (= list position) and the molecule's spectra (first <= 8 valid, packed like
S0: top 64 peaks, float32 m/z). Asserts keys, forms and truth (and pol) equal reports/val/mfl/cache.pkl exactly, list by
list (leak check 5). All candidate SMILES are featurized with frag_atoms into a panel store of the S0 layout, so the
eval kernel needs no fragment enumeration.
Where it runs: in the S0 kernel K1 (k4 CPU), right after build_nis. It reuses nrr/eval_nrr.py loaders (spectra_by,
FHE lists, smiles_to_inchikey14), which import torch and scan the ms2 columns of train.parquet (~1 min, ~1-2 GB peak):
not tiny, so not on the laptop (LAPTOP RULE); `--limit N` (first N lists per panel) is the light local check.
    python EXP/EXP002/nis/panels_nis.py --out DIR [--limit 20] [--workers 4]
Writes DIR/panels/: panels_nis.pkl, pstore_*.npy, pspec_*.npy, panels_meta.json.
"""
import argparse
import importlib.util
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def _load(name, rel):
    m = sys.modules.get(name)
    if m is not None and Path(getattr(m, '__file__', '') or '.').resolve() == (ROOT / rel).resolve():
        return m
    s = importlib.util.spec_from_file_location(name, ROOT / rel); m = importlib.util.module_from_spec(s)
    sys.modules[name] = m; s.loader.exec_module(m)
    return m


BN = _load('build_nis', 'EXP/EXP002/nis/build_nis.py')
MFL = _load('eval_mfl', 'EXP/EXP002/mfl/eval_mfl.py')
EV = MFL.EV
FHE = EV.FHE
np_, pd = np, EV.pd
T0 = time.time()


def log(*a):
    print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)


def first_spectra(g):
    """First <= BN.MAX_SPEC valid spectra of a spectra DataFrame, packed records (S0 rule)."""
    recs = []
    if g is None:
        return recs
    for r in g.itertuples(index=False):
        rec = BN.spec_record(r.ms2_mzs, r.ms2_normalized_intensities, float(r.precursor_mz), r.adduct, r.ionization_mode,
                             getattr(r, 'collision_energy_ev', None))
        if rec is not None:
            recs.append(rec)
        if len(recs) == BN.MAX_SPEC:
            break
    return recs


def panel_h(limit, fc):
    mols = pd.read_parquet(EV.H_DIR / 'mols.parquet').sort_values('sel_rank').reset_index(drop=True)
    C = pd.read_parquet(EV.H_DIR / 'cands.parquet')
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = FHE.load_models(EV.H_DIR, counts)
    lists = FHE.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    n = limit or len(lists)
    spec = EV.spectra_by(set(mols.ik14[:n]), {'enveda-180'})
    W = {'ice': 1.0, 'gl': 1.0, 'e1': 1.0}
    out = []
    for j, (L, ik, pol, mid) in enumerate(zip(lists[:n], mols.ik14, mols.polarity, mols.mid)):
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
        c = [smis[i] for i in keep]
        g = spec.get(ik)
        out.append(dict(mid=mid, ik14=ik, keys=[L['keys'][i] for i in keep], truth=np.asarray([L['truth'][i] for i in keep]),
                        forms=[MFL.formula(s, fc) for s in c], pol=pol, smiles=c, recs=first_spectra(g),
                        adducts=sorted(set(g.adduct)) if g is not None else []))
    return out


def panel_n(which, limit, fc):
    lab = pd.read_csv(ROOT / 'reports/val/npx_contract/val_labels.csv')
    man = pd.read_parquet(ROOT / 'reports/val/npx_contract/query_manifest.parquet')
    t = EV.pds.dataset(str(EV.TRAIN)).to_table(filter=EV.pc.field('ingest_lib') == 'enveda-np-examples').to_pandas().reset_index(drop=True)
    assert len(t) == len(man) and (t.inchikey14.values[man.np_source_row.values] == man.inchikey14.values).all()
    q = {m: t.iloc[g.np_source_row.values] for m, g in man.groupby('molecule_id', sort=False)}
    truth = dict(zip(lab.molecule_id, lab.metric_key))
    sub = pd.read_csv(ROOT / f'reports/val/enveda-exp002-npx-{which}-full/submission.csv', dtype=str, keep_default_na=False)
    out = []
    for m, v in list(zip(sub.molecule_id, sub.smiles))[:limit or len(sub)]:
        c = v.split(';')[:25]
        keys = [EV.smiles_to_inchikey14(s) for s in c]
        g = q.get(m)
        sd = MFL.spec_dicts(g) if g is not None else []
        pol = 'pos' if all(x['mode'] > 0 for x in sd) else ('neg' if all(x['mode'] < 0 for x in sd) else 'mixed')
        out.append(dict(mid=m, keys=keys, truth=np.asarray([k == truth[m] for k in keys]), forms=[MFL.formula(s, fc) for s in c],
                        pol=pol, smiles=c, recs=first_spectra(g), adducts=sorted(set(g.adduct)) if g is not None else []))
    return out


def parity(panels, cache):
    """Leak check 5: keys, forms, truth and pol equal reports/val/mfl/cache.pkl list by list."""
    res = {}
    for p, xs in panels.items():
        ref = cache[p][:len(xs)]
        for j, (x, r) in enumerate(zip(xs, ref)):
            assert (x is None) == (r is None), (p, j, 'None mismatch')
            if x is None:
                continue
            assert x['keys'] == r['keys'], (p, j, 'keys')
            assert x['forms'] == r['forms'], (p, j, 'forms')
            assert np.array_equal(np.asarray(x['truth'], bool), np.asarray(r['truth'], bool)), (p, j, 'truth')
            assert x['pol'] == r['pol'], (p, j, 'pol')
        res[p] = dict(n=len(xs), n_none=sum(x is None for x in xs), parity='exact')
    return res


def _feat(chunk):
    return BN.featurize_many(chunk)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    out = Path(a.out) / 'panels'; out.mkdir(parents=True, exist_ok=True)
    fc = {}
    panels = {'H': panel_h(a.limit, fc)}; log('H dumped', len(panels['H']))
    for w in ('lib', 'dbdrop'):
        panels[f'N_{w}'] = panel_n(w, a.limit, fc); log(f'N_{w} dumped', len(panels[f'N_{w}']))
    cache = pickle.loads((ROOT / 'reports/val/mfl/cache.pkl').read_bytes())
    meta = dict(rule='D-2026-10-28-05', parity=parity(panels, cache), limit=a.limit)
    log('parity with mfl/cache.pkl: exact', meta['parity'])
    smi = sorted({s for xs in panels.values() for x in xs if x for s in x['smiles'] if isinstance(s, str) and s})
    sid = {s: i for i, s in enumerate(smi)}
    import multiprocessing as mp
    FR = BN.FR; BN.FA.fragments('CCOC(=O)c1ccccc1O'); FR.warmup()
    chunks = [smi[i:i + 500] for i in range(0, len(smi), 500)]
    if a.workers > 1:
        with mp.get_context('fork' if sys.platform != 'win32' else 'spawn').Pool(a.workers) as P:
            frs = [f for part in P.imap(_feat, chunks) for f in part]
    else:
        frs = [f for c in chunks for f in _feat(c)]
    st = BN.store_arrays(frs)
    for k, v in st.items():
        np.save(out / f'pstore_{k}.npy', v)
    recs, nrec = [], 0
    for xs in panels.values():
        for x in xs:
            if not x:
                continue
            x['cand'] = np.array([sid.get(s, -1) if isinstance(s, str) else -1 for s in x['smiles']], np.int64)
            x['spec'] = np.arange(nrec, nrec + len(x['recs'])); recs += x['recs']; nrec += len(x['recs'])
            del x['recs']
    for k, v in BN.spec_arrays(recs).items():
        np.save(out / f'pspec_{k}.npy', v)
    (out / 'panels_nis.pkl').write_bytes(pickle.dumps(panels))
    meta.update(n_smiles=len(smi), n_unparsable=int((st['valid'] == 0).sum()), n_spectra=nrec,
                lists_without_spectra={p: sum(1 for x in xs if x and len(x['spec']) == 0) for p, xs in panels.items()},
                secs=round(time.time() - T0))
    (out / 'panels_meta.json').write_text(json.dumps(meta, indent=1))
    log('panels written', json.dumps(meta))


if __name__ == '__main__':
    main()
