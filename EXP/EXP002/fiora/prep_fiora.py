"""expA185 (D-2026-10-29-01): inputs for the FIORA-OS shadow eval.

Same lists as expA178 (EXP/EXP002/mfl/eval_mfl.py build_cache) without the MFL scoring: H = HOLD-180 25-lists,
N_lib / N_dbdrop = NPX final lists. Writes
  tmp/fiora_job/queries.parquet   molecule_id ('H|mid' or 'N|mid'), adduct, collision_energy_ev, spectrum, precursor
  tmp/fiora_job/cands.json        {molecule_id: [smiles, ...]} (N = union of the lib and dbdrop lists)
  reports/val/fiora/lists.pkl     {panel: [dict(mid, smiles, keys, truth, forms, pol, msnlib) | None]}
    python EXP/EXP002/fiora/prep_fiora.py
"""
import importlib.util
import json
import pickle
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('ev', ROOT / 'EXP/EXP002/nrr/eval_nrr.py')
EV = importlib.util.module_from_spec(_s); _s.loader.exec_module(EV)
np, pd = EV.np, EV.pd
FHE = EV.FHE
_s = importlib.util.spec_from_file_location('mfl', ROOT / 'EXP/EXP002/mfl/eval_mfl.py')
MFL = importlib.util.module_from_spec(_s); _s.loader.exec_module(MFL)
JOB = ROOT / 'tmp/fiora_job'
OUT = ROOT / 'reports/val/fiora'
QCOLS = ['adduct', 'collision_energy_ev', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz']


def pol_of(g):
    m = [str(x).lower().startswith('pos') for x in g.ionization_mode]
    return 'pos' if all(m) else ('neg' if not any(m) else 'mixed')


def main():
    JOB.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    t0, fc, lists, cands, qparts = time.time(), {}, {}, {}, []
    mols = pd.read_parquet(EV.H_DIR / 'mols.parquet').sort_values('sel_rank').reset_index(drop=True)
    C = pd.read_parquet(EV.H_DIR / 'cands.parquet')
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = FHE.load_models(EV.H_DIR, counts)
    hl = FHE.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    spec = EV.spectra_by(set(mols.ik14), {'enveda-180'})
    W = {'ice': 1.0, 'gl': 1.0, 'e1': 1.0}
    H = []
    for L, ik, pol in zip(hl, mols.ik14, mols.polarity):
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
        mid = 'H|' + str(L['mid'])
        H.append(dict(mid=mid, smiles=c, keys=[L['keys'][i] for i in keep], truth=np.asarray([L['truth'][i] for i in keep]),
                      forms=[MFL.formula(s, fc) for s in c], pol=pol, msnlib=False))
        cands[mid] = c
        g = spec.get(ik)
        if g is not None:
            q = g[QCOLS].copy(); q.insert(0, 'molecule_id', mid); qparts.append(q)
    lists['H'] = H
    print('H', len(H), f'{time.time() - t0:.0f}s', flush=True)

    lab = pd.read_csv(ROOT / 'reports/val/npx_contract/val_labels.csv')
    man = pd.read_parquet(ROOT / 'reports/val/npx_contract/query_manifest.parquet')
    t = EV.pds.dataset(str(EV.TRAIN)).to_table(filter=EV.pc.field('ingest_lib') == 'enveda-np-examples').to_pandas().reset_index(drop=True)
    assert len(t) == len(man) and (t.inchikey14.values[man.np_source_row.values] == man.inchikey14.values).all()
    q = {m: t.iloc[g.np_source_row.values] for m, g in man.groupby('molecule_id', sort=False)}
    truth = dict(zip(lab.molecule_id, lab.metric_key))
    msn = EV.pds.dataset(str(EV.TRAIN)).to_table(filter=(EV.pc.field('ingest_lib') == 'pluskal_ms2') &
                                                 EV.pc.field('inchikey14').isin(sorted(set(truth.values()))),
                                                 columns=['inchikey14']).column('inchikey14').to_pylist()
    msn = set(msn)
    for which in ('lib', 'dbdrop'):
        sub = pd.read_csv(ROOT / f'reports/val/enveda-exp002-npx-{which}-full/submission.csv', dtype=str, keep_default_na=False)
        N = []
        for m, v in zip(sub.molecule_id, sub.smiles):
            c = v.split(';')[:25]
            keys = [EV.smiles_to_inchikey14(s) for s in c]
            mid = 'N|' + str(m)
            N.append(dict(mid=mid, smiles=c, keys=keys, truth=np.asarray([k == truth[m] for k in keys]),
                          forms=[MFL.formula(s, fc) for s in c], pol=pol_of(q[m]) if m in q else '', msnlib=truth[m] in msn))
            cands[mid] = list(dict.fromkeys(cands.get(mid, []) + c))
        lists[f'N_{which}'] = N
        print(f'N_{which}', len(N), 'truth in MSnLib', sum(x['msnlib'] for x in N), f'{time.time() - t0:.0f}s', flush=True)
    for m, g in q.items():
        x = g[QCOLS].copy(); x.insert(0, 'molecule_id', 'N|' + str(m)); qparts.append(x)

    Q = pd.concat(qparts, ignore_index=True)
    Q['ms2_mzs'] = Q.ms2_mzs.map(lambda a: np.asarray(a, np.float64))
    Q['ms2_normalized_intensities'] = Q.ms2_normalized_intensities.map(lambda a: np.asarray(a, np.float64))
    Q.to_parquet(JOB / 'queries.parquet', index=False)
    (JOB / 'cands.json').write_text(json.dumps(cands))
    (OUT / 'lists.pkl').write_bytes(pickle.dumps(lists))
    ce = pd.to_numeric(Q.collision_energy_ev.map(lambda v: np.mean(v) if np.ndim(v) else v), errors='coerce')
    print('queries', len(Q), 'molecules', Q.molecule_id.nunique(), 'candidates', sum(map(len, cands.values())),
          'adducts', Q.adduct.value_counts().head(6).to_dict(), 'CE', ce.describe().round(1).to_dict(), flush=True)


if __name__ == '__main__':
    main()
