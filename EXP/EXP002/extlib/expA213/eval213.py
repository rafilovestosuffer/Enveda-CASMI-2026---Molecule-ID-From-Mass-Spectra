"""expA213 reading (rule reports/expA213_prereg_2026-11-13.md; C_ columns = MSnLib source D). Evaluator = expA196 eval_extlib.py (worktree
claude/deep-research-gold-0d691a), same ids, keys, insertion and bootstrap; arm = A u B overlay + source-C fallback.
    .venv/Scripts/python.exe EXP/EXP002/extlib/expA210/eval210.py <extlib210_matches.parquet>"""
import sys, json
import numpy as np, pandas as pd
import pyarrow.dataset as ds
R = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
sys.path.insert(0, R); sys.path.insert(0, R + '/EXP/EXP002/harness')
from npx_validation import taut_key_nostrip
TAU = 0.80
_k = {}
def key(s):
    if s is None:
        return None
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
def put1(lst, smi):
    return [smi] + [s for s in lst if s != smi] if smi in lst else ([smi] + lst)[:25]
def boot(x, B=10000, seed=0):
    rng = np.random.default_rng(seed); m = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))

M = pd.read_parquet(sys.argv[1])
H, N = M[M.panel == 'H'].copy(), M[M.panel == 'N'].copy()
assert len(H) == 1200, len(H)
q = ds.dataset(R + '/data/raw/train.parquet').to_table(columns=['normalized_smiles'],
                                                        filter=ds.field('ingest_lib') == 'enveda-np-examples').to_pandas()
q['metric_key'] = q.normalized_smiles.map(key)
mapping = {k: f'npx_{i:04d}' for i, k in enumerate(sorted(q.metric_key.unique()))}
N['metric_key'] = N.truth_smiles.map(key)
N['molecule_id'] = N.metric_key.map(mapping)
# one row per molecule: the row with the best overall match of the arm (AB fire first, else C), as expA196 keeps best 'all'
N['arm_cos'] = np.where(N.AB_cos >= TAU, 2.0 + N.AB_cos, N.C_cos)
N = N.sort_values('arm_cos', ascending=False).drop_duplicates('molecule_id')
sub = pd.read_csv(R + '/reports/val/enveda-exp002-npx-dbdrop-full/submission.csv').set_index('molecule_id').smiles
assert len(N) == 250 and N.molecule_id.isin(sub.index).all()
H['truth_key'] = H.truth_smiles.map(key)

out = dict(H_molecules=len(H), N_molecules=len(N))
# reproduction check vs expA196 (N fires 141, H fires 0 at TAU 0.80)
out['repro_AB_fires'] = dict(H=int((H.AB_cos >= TAU).sum()), N=int((N.AB_cos >= TAU).sum()))
hC = H[(H.AB_cos < TAU) & (H.C_cos >= TAU)]
out['H_C_fallback_fires'] = len(hC)
out['H_C_fires_with_truth_key'] = int((hC.C_smiles.map(key) == hC.truth_key).sum())
out['H_C_fires_by_source'] = hC.C_src.value_counts().to_dict()
nC = N[(N.AB_cos < TAU) & (N.C_cos >= TAU)]
corr = nC.C_smiles.map(key) == nC.metric_key
out['N_C_fallback_fires'] = len(nC)
out['N_C_precision'] = float(corr.mean()) if len(nC) else float('nan')
out['N_C_fires_by_source'] = nC.C_src.value_counts().to_dict()
d, g1, l1, w, l = [], 0, 0, 0, 0
for r in N.itertuples(index=False):
    lst = [s for s in str(sub[r.molecule_id]).split(';') if s][:25]
    base = put1(lst, r.AB_smiles) if (r.AB_cos >= TAU and r.AB_smiles) else lst
    arm = put1(base, r.C_smiles) if (r.AB_cos < TAU and r.C_cos >= TAU and r.C_smiles) else base
    b, a = rr(base, r.metric_key), rr(arm, r.metric_key)
    d.append(a - b); g1 += (a == 1) & (b < 1); l1 += (b == 1) & (a < 1); w += a > b; l += a < b
mean, lo, hi = boot(np.array(d))
out.update(N_delta=mean, N_ci=[lo, hi], N_wins=int(w), N_losses=int(l), N_rank1_gain=int(g1), N_rank1_loss=int(l1))
# reported only
out['coverage'] = dict(H_truth_in_A=int(H.truth_in_A.sum()), H_truth_in_C=int(H.truth_in_C.sum()),
                       N_truth_in_A=int(N.truth_in_A.sum()), N_truth_in_C=int(N.truth_in_C.sum()))
out['reported_pooled_max_fires'] = dict(H=int((H.all_cos >= TAU).sum()), N=int((N.all_cos >= TAU).sum()))
print(json.dumps(out, indent=1, default=str))
repro = out['repro_AB_fires'] == dict(H=0, N=141)
ok = (out['H_C_fallback_fires'] <= 6 and len(nC) > 0 and out['N_C_precision'] >= 0.80 and mean > 0 and lo > 0)
print('\nREPRODUCTION (AB fires H 0 / N 141):', 'OK' if repro else 'MISMATCH -> not a reading')
print('PRE-REGISTERED VERDICT (expA213):', ('PASS' if ok else 'FAIL') if repro else 'NO READING',
      f"(H C fires {out['H_C_fallback_fires']}, N C fires {len(nC)}, precision {out['N_C_precision']:.3f}, "
      f"delta {mean:+.4f} [{lo:+.4f}, {hi:+.4f}], W/L {w}/{l})")

# reported only (not a gate): remediation arm B u D replaces A u B
BD = np.where(N.B_cos >= N.C_cos, N.B_cos, N.C_cos); BDs = np.where(N.B_cos >= N.C_cos, N.B_smiles, N.C_smiles)
hBD = np.maximum(H.B_cos, H.C_cos) >= TAU
rem_d0, rem_d1 = [], []
for r, c_, s_ in zip(N.itertuples(index=False), BD, BDs):
    lst = [s for s in str(sub[r.molecule_id]).split(';') if s][:25]
    ab = put1(lst, r.AB_smiles) if (r.AB_cos >= TAU and r.AB_smiles) else lst
    bd = put1(lst, s_) if (c_ >= TAU and s_) else lst
    rem_d0.append(rr(bd, r.metric_key) - rr(lst, r.metric_key)); rem_d1.append(rr(bd, r.metric_key) - rr(ab, r.metric_key))
print('REMEDIATION (reported): H BuD fires', int(hBD.sum()), '| N BuD vs none', boot(np.array(rem_d0)), '| vs AuB', boot(np.array(rem_d1)))
