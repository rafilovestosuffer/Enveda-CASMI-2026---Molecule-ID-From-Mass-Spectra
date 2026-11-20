"""expA222 calibration: adduct-matched, evidence-count LVR on enveda-np-examples with a dev/confirm split.

Per (np-example structure T, same-formula candidate c), keeps every reference of c whose adduct equals a query adduct of T,
with its max similarity over the adduct-matched query spectra. Selection of (T_sim, R) uses the dev half only; the
confirm half checks the selected pair. Rules: reports/expA222_prereg_2026-11-20.md.
usage: python calibrate2.py <npform_rows.parquet> <out.json>
"""
import sys, json, time, random
import numpy as np, pandas as pd, pyarrow.parquet as pq
from lvr_sim import clean, entropy_sim

TS = [0.10, 0.15, 0.20, 0.25, 0.30]
RS = [1, 2, 3, 4, 6, 8]
SEED, DRAWS = 222, 20
src, out = sys.argv[1], sys.argv[2]
t0 = time.time()
df = pq.read_table(src, columns=['ingest_lib', 'inchikey14', 'molecular_formula', 'ionization_mode', 'adduct',
                                 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']).to_pandas()
df['pk'] = [clean(a, b, c) for a, b, c in zip(df.ms2_mzs, df.ms2_normalized_intensities, df.precursor_mz)]
df = df[df.pk.notna()].drop(columns=['ms2_mzs', 'ms2_normalized_intensities']).reset_index(drop=True)
q = df[df.ingest_lib == 'enveda-np-examples']
r = df[df.ingest_lib != 'enveda-np-examples']
rby = {k: g for k, g in r.groupby('molecular_formula')}
cand = []   # one row per (T, c): list of adduct-matched reference maxima
for T, qT in q.groupby('inchikey14'):
    rf = rby.get(qT.molecular_formula.iloc[0])
    if rf is None:
        continue
    qa = {}
    for a, p in zip(qT.adduct, qT.pk):
        qa.setdefault(a, []).append(p)
    for c, rc in rf.groupby('inchikey14'):
        vals = []
        for a, p in zip(rc.adduct, rc.pk):
            if a in qa:
                vals.append(max(entropy_sim(x, p) for x in qa[a]))
        cand.append(dict(T=T, c=c, truth=(c == T), vals=vals))
print('scored', len(cand), round(time.time() - t0, 1), flush=True)

keys = sorted({x['T'] for x in cand})
random.Random(SEED).shuffle(keys)
half = {k: ('dev' if i < len(keys) // 2 else 'confirm') for i, k in enumerate(keys)}


def rates(part, Tsim, R):
    rng = random.Random(SEED)
    tr = [x for x in cand if x['truth'] and half[x['T']] == part]
    iso = [x for x in cand if not x['truth'] and half[x['T']] == part]
    rej_all, rej_R = [], []
    for x in tr:
        v = x['vals']
        rej_all.append(len(v) >= R and max(v) < Tsim)
        if len(v) >= R:
            hits = sum(max(rng.sample(v, R)) < Tsim for _ in range(DRAWS))
            rej_R.append(hits / DRAWS)
        else:
            rej_R.append(0.0)
    iso_rej = [len(x['vals']) >= R and max(x['vals']) < Tsim for x in iso]
    return dict(n_truth=len(tr), n_iso=len(iso), truth_rej_all=float(np.mean(rej_all)), truth_rej_R=float(np.mean(rej_R)),
                iso_rej=float(np.mean(iso_rej)), truth_with_R=int(sum(len(x['vals']) >= R for x in tr)),
                iso_with_R=int(sum(len(x['vals']) >= R for x in iso)))


table = {p: {f'{t}|{R}': rates(p, t, R) for t in TS for R in RS} for p in ('dev', 'confirm')}
ok = [(k, v) for k, v in table['dev'].items() if v['truth_rej_R'] <= 0.030 and v['truth_rej_all'] <= 0.010]
sel = None
if ok:
    sel = sorted(ok, key=lambda kv: (-kv[1]['iso_rej'], -int(kv[0].split('|')[1]), float(kv[0].split('|')[0])))[0][0]
conf = table['confirm'][sel] if sel else None
passed = bool(sel and conf['truth_rej_R'] <= 0.045 and conf['truth_rej_all'] <= 0.015 and conf['iso_rej'] >= 0.20)
rep = dict(selected=sel, dev=table['dev'].get(sel) if sel else None, confirm=conf, confirm_pass=passed,
           n_dev=sum(1 for v in half.values() if v == 'dev'), n_confirm=sum(1 for v in half.values() if v == 'confirm'),
           table=table, seconds=round(time.time() - t0, 1))
json.dump(rep, open(out, 'w'), indent=1)
pd.DataFrame([dict(T=x['T'], c=x['c'], truth=x['truth'], n=len(x['vals']), smax=max(x['vals']) if x['vals'] else -1.0,
                   half=half[x['T']]) for x in cand]).to_parquet(out.replace('.json', '_rows.parquet'))
print(json.dumps({k: rep[k] for k in ('selected', 'dev', 'confirm', 'confirm_pass', 'n_dev', 'n_confirm', 'seconds')}, indent=1))
