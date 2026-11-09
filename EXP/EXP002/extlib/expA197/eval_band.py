"""expA197 reading (rule D-2026-11-09-05): ExtLib rank-2 band 0.70 <= cos < 0.80 on top of the TAU 0.80 rank-1 overlay.
    .venv python EXP/EXP002/extlib/expA197/eval_band.py reports/val/expA196/extlib_matches.parquet
Same data, molecule ids and insertion semantics as EXP/EXP002/extlib/expA196/eval_extlib.py (no library_max protection on
N, as there: the dbdrop lists come from a run with the truth removed from the pool)."""
import sys, json
import numpy as np, pandas as pd
import pyarrow.dataset as ds
R = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
sys.path.insert(0, R); sys.path.insert(0, R + '/EXP/EXP002/harness')
from npx_validation import taut_key_nostrip
TAU, LO = 0.80, 0.70
_k = {}
def key(s):
    if s not in _k:
        try:
            _k[s] = taut_key_nostrip(s)
        except Exception:
            _k[s] = None
    return _k[s]
def rr(lst, t):
    for i, s in enumerate(lst[:25]):
        if key(s) == t:
            return 1.0 / (i + 1)
    return 0.0
def boot(x, B=10000, seed=0):
    rng = np.random.default_rng(seed); m = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
def put(lst, s, pos):
    """Place s at 0-based position pos: no change if already at or above pos; moved if lower; inserted and cut if absent."""
    if s in lst[:pos + 1]:
        return lst
    rest = [x for x in lst if x != s]
    return (rest[:pos] + [s] + rest[pos:])[:25]

M = pd.read_parquet(sys.argv[1])
H, N = M[M.panel == 'H'].copy(), M[M.panel == 'N'].copy()
assert len(H) == 1200, len(H)
q = ds.dataset(R + '/data/raw/train.parquet').to_table(columns=['normalized_smiles'],
                                                        filter=ds.field('ingest_lib') == 'enveda-np-examples').to_pandas()
q['metric_key'] = q.normalized_smiles.map(key)
mapping = {k: f'npx_{i:04d}' for i, k in enumerate(sorted(q.metric_key.unique()))}
N['metric_key'] = N.truth_smiles.map(key)
N['molecule_id'] = N.metric_key.map(mapping)
N = N.sort_values('all_cos', ascending=False).drop_duplicates('molecule_id')
sub = pd.read_csv(R + '/reports/val/enveda-exp002-npx-dbdrop-full/submission.csv').set_index('molecule_id').smiles
assert len(N) == 250 and N.molecule_id.isin(sub.index).all()

H['truth_key'] = H.truth_smiles.map(key)
band = lambda df: df[(df.all_cos >= LO) & (df.all_cos < TAU) & df.all_smiles.astype(bool)]
hb = band(H)
nb = band(N)
corr = nb.all_smiles.map(key) == nb.metric_key
d, g, l = [], 0, 0
for r in N.itertuples(index=False):
    lst = [s for s in str(sub[r.molecule_id]).split(';') if s][:25]
    if r.all_cos >= TAU and r.all_smiles:
        lst = put(lst, r.all_smiles, 0)                       # child-098 (rank-1 overlay)
    b = rr(lst, r.metric_key)
    a = rr(put(lst, r.all_smiles, 1), r.metric_key) if (LO <= r.all_cos < TAU and r.all_smiles) else b
    d.append(a - b); g += a > b; l += a < b
mean, lo, hi = boot(np.array(d))
out = dict(H_band_fires=len(hb), H_band_fires_with_truth_key=int((hb.all_smiles.map(key) == hb.truth_key).sum()),
           H_band_by_source=hb.all_src.value_counts().to_dict(),
           N_band_fires=len(nb), N_precision=float(corr.mean()) if len(nb) else float('nan'),
           N_band_by_source=nb.all_src.value_counts().to_dict(),
           N_delta=mean, N_ci=[lo, hi], N_wins=int(g), N_losses=int(l))
print(json.dumps(out, indent=1))
ok = out['H_band_fires'] <= 12 and out['N_precision'] >= 0.40 and mean > 0 and lo > 0
print('\nPRE-REGISTERED VERDICT (D-2026-11-09-05):', 'PASS -> child-099 = child-098 + rank-2 band' if ok else 'FAIL -> band closed')
