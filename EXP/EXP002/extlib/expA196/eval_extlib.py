"""expA196 reading (rule D-2026-11-09-01).
    .venv python EXP/EXP002/extlib/expA196/eval_extlib.py <extlib_matches.parquet>
H: false-fire rate f = fires / 1,200 (every H truth is absent from both libraries; a fire with the truth's key is reported).
N: precision p = fires whose structure has the truth's metric key / fires; net MRR delta on the NPX dbdrop final lists
(reports/val/enveda-exp002-npx-dbdrop-full/submission.csv, molecule ids as in reports/mass_lab/eval_mass.py) with the overlay's
insertion rule (present -> moved to rank 1; absent -> inserted at rank 1, list cut to 25); paired bootstrap 10,000, seed 0."""
import sys, json
import numpy as np, pandas as pd
import pyarrow.dataset as ds
R = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
sys.path.insert(0, R); sys.path.insert(0, R + '/EXP/EXP002/harness')
from npx_validation import taut_key_nostrip
TAUS = [0.80, 0.85, 0.90]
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

M = pd.read_parquet(sys.argv[1])
H, N = M[M.panel == 'H'].copy(), M[M.panel == 'N'].copy()
assert len(H) == 1200, len(H)
out = dict(H_molecules=len(H), N_smiles=len(N))
# N ids exactly as eval_mass.py
q = ds.dataset(R + '/data/raw/train.parquet').to_table(columns=['normalized_smiles'],
                                                        filter=ds.field('ingest_lib') == 'enveda-np-examples').to_pandas()
q['metric_key'] = q.normalized_smiles.map(key)
mapping = {k: f'npx_{i:04d}' for i, k in enumerate(sorted(q.metric_key.unique()))}
N['metric_key'] = N.truth_smiles.map(key)
N['molecule_id'] = N.metric_key.map(mapping)
N = N.sort_values('all_cos', ascending=False).drop_duplicates('molecule_id')      # one row per molecule: its best match
sub = pd.read_csv(R + '/reports/val/enveda-exp002-npx-dbdrop-full/submission.csv').set_index('molecule_id').smiles
assert len(N) == 250 and N.molecule_id.isin(sub.index).all()
H['truth_key'] = H.truth_smiles.map(key)
for t in TAUS:
    fh = H[H.all_cos >= t]
    fh_ok = int((fh.all_smiles.map(key) == fh.truth_key).sum())
    fn = N[N.all_cos >= t]
    corr = fn.all_smiles.map(key) == fn.metric_key
    d, g1, l1 = [], 0, 0
    for r in N.itertuples(index=False):
        lst = [s for s in str(sub[r.molecule_id]).split(';') if s][:25]
        b = rr(lst, r.metric_key)
        if r.all_cos >= t and r.all_smiles:
            new = [r.all_smiles] + [s for s in lst if s != r.all_smiles] if r.all_smiles in lst else ([r.all_smiles] + lst)[:25]
            a = rr(new, r.metric_key)
        else:
            a = b
        d.append(a - b); g1 += (a == 1) & (b < 1); l1 += (b == 1) & (a < 1)
    mean, lo, hi = boot(np.array(d))
    p = float(corr.mean()) if len(fn) else float('nan')
    out[f'TAU_{t:.2f}'] = dict(H_fires=len(fh), H_fire_rate=len(fh) / 1200, H_fires_with_truth_key=fh_ok,
                               H_fires_by_source=fh.all_src.value_counts().to_dict(),
                               N_fires=len(fn), N_precision=p, N_fires_by_source=fn.all_src.value_counts().to_dict(),
                               N_dbdrop_delta=mean, N_ci=[lo, hi], N_rank1_gain=int(g1), N_rank1_loss=int(l1),
                               N_near_identical_fires=int((fn.all_cos > 0.995).sum()))
print(json.dumps(out, indent=1))
print('\nPRE-REGISTERED VERDICT (D-2026-11-09-01)')
for t in TAUS:
    v = out[f'TAU_{t:.2f}']
    ok = v['H_fires'] <= 6 and v['N_precision'] >= 0.80 and v['N_dbdrop_delta'] > 0 and v['N_ci'][0] > 0
    print(f'   TAU {t:.2f}: {"PASS" if ok else "fail"}  (H fires {v["H_fires"]}, N precision {v["N_precision"]:.3f}, '
          f'N delta {v["N_dbdrop_delta"]:+.4f} [{v["N_ci"][0]:+.4f}, {v["N_ci"][1]:+.4f}])')
    if ok:
        print(f'PASS -> child-098 = Pick B (child-096) + overlay at TAU {t:.2f} with library_max protection'); break
else:
    print('FAIL -> ExtLib closed (no other TAU, no K retune)')
