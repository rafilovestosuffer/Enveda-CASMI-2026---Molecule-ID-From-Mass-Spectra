"""LVR calibration on enveda-np-examples (same instrument and processing as the hidden test; class-1-like).
For each np-example structure T: queries = its own timsTOF spectra; candidates = every same-formula structure
with reference spectra in other train libraries. S(c) = max entropy_sim over (query, reference) pairs of the
same ionization mode. Reports truth-rejection and isomer-rejection rates over a threshold grid, for the full
reference set and for sparse-reference worst cases (the truth keeps only 1 or 2 random references, or only its
worst single library), so the threshold is chosen for class-1 truths with few public spectra.
Usage: python calibrate.py <npform_rows.parquet> <out.json>
"""
import sys, json, time, random
import numpy as np, pandas as pd, pyarrow.parquet as pq
from lvr_sim import clean, entropy_sim

src, out = sys.argv[1], sys.argv[2]
t0 = time.time()
df = pq.read_table(src, columns=['ingest_lib', 'inchikey14', 'molecular_formula', 'ionization_mode', 'adduct',
                                 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']).to_pandas()
df['pk'] = [clean(a, b, c) for a, b, c in zip(df.ms2_mzs, df.ms2_normalized_intensities, df.precursor_mz)]
df = df[df.pk.notna()].drop(columns=['ms2_mzs', 'ms2_normalized_intensities']).reset_index(drop=True)
print('prepared', len(df), round(time.time() - t0, 1), flush=True)
q = df[df.ingest_lib == 'enveda-np-examples']
r = df[df.ingest_lib != 'enveda-np-examples']
rby = {k: g for k, g in r.groupby('molecular_formula')}
rows = []; truth_pairs = []
for T, qT in q.groupby('inchikey14'):
    form = qT.molecular_formula.iloc[0]
    rf = rby.get(form)
    if rf is None:
        continue
    qs = list(zip(qT.ionization_mode, qT.pk))
    for c, rc in rf.groupby('inchikey14'):
        refs = list(zip(rc.ionization_mode, rc.pk, rc.ingest_lib))
        sims = []  # one entry per reference spectrum with a same-mode query: (max over queries, library)
        for rm, rp, lib in refs:
            vals = [entropy_sim(qp, rp) for qm, qp in qs if qm == rm]
            if vals:
                sims.append((max(vals), lib))
        S = max(s for s, _ in sims) if sims else -1.0
        rows.append(dict(T=T, cand=c, is_truth=(c == T), S=S, n_pairs=len(sims)))
        if c == T and sims:
            truth_pairs.append((T, sims))
res = pd.DataFrame(rows)
print('scored', len(res), round(time.time() - t0, 1), flush=True)
grid = [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5]
tr = res[res.is_truth & (res.S >= 0)]; iso = res[~res.is_truth & (res.S >= 0)]
# sparse-reference truths: per truth, reference subsets
rng = random.Random(187)
def per_truth_variant(fn):
    vals = []
    for T, sims in truth_pairs:
        vals.append(fn(sims))
    return np.array(vals)
def worst_lib(sims):
    by = {}
    for s, lib in sims:
        by[lib] = max(by.get(lib, 0.0), s)
    return min(by.values())
def k_random_refs(k):
    def f(sims):
        pick = rng.sample(sims, min(k, len(sims)))
        return max(s for s, _ in pick)
    return f
variants = {'all_refs': tr.S.values, 'worst_single_library': per_truth_variant(worst_lib)}
for k in (1, 2, 4, 8):
    variants[f'{k}_random_refs'] = per_truth_variant(k_random_refs(k))
report = {'n_truth_with_refs': int(len(tr)), 'n_isomers_with_refs': int(len(iso)),
          'molecules': int(res['T'].nunique()), 'grid': grid,
          'isomer_rejected': {str(t): float((iso.S < t).mean()) for t in grid},
          'truth_rejected': {v: {str(t): float((x < t).mean()) for t in grid} for v, x in variants.items()},
          'truth_S_quantiles': {v: [float(np.quantile(x, p)) for p in (0.01, 0.02, 0.05, 0.1, 0.25, 0.5)] for v, x in variants.items()},
          'truth_top_S_share': float(res[res.S >= 0].sort_values('S', ascending=False).groupby('T').head(1).is_truth.mean()),
          'seconds': round(time.time() - t0, 1)}
json.dump(report, open(out, 'w'), indent=1)
res.to_parquet(out.replace('.json', '_rows.parquet'))
print(json.dumps({k: report[k] for k in ('isomer_rejected', 'truth_rejected')}, indent=1))
