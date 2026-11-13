"""expA214 reading (rule reports/expA214_prereg_2026-11-13.md).
    .venv python EXP/EXP002/harness/read_expA214.py reports/val/expA214/replay_results
Paired bootstrap over molecules (10,000, seed 0) of reciprocal-rank deltas from replay_ranks.csv (rank 0 = absent)."""
import sys, json
import numpy as np, pandas as pd
D = sys.argv[1]
R = pd.read_csv(f'{D}/replay_ranks.csv', index_col=0)
S = json.load(open(f'{D}/replay_scores.json'))
rr = R.apply(lambda c: np.where(c > 0, 1.0 / c.replace(0, np.nan), 0.0)).fillna(0.0)
def boot(x, B=10000, seed=0):
    x = np.asarray(x, float); rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
print('molecules', len(R), '| files', len(R.columns), '| info', S.get('info'), '| total s', S.get('seconds_total'))
for c in sorted(rr.columns, key=lambda c: -rr[c].mean()):
    print(f'{rr[c].mean():.4f}  top1 {(R[c] == 1).mean():.3f}  top25 {(R[c] > 0).mean():.3f}  {c}')
pre, c98, c99 = 'submission_pre_apex_extlib.csv', 'submission_c098.csv', 'submission.csv'
ok = all(c in rr for c in (pre, c98, c99)) and len(R) >= 200 and (R[pre] > 0).mean() > 0.5
print('\nHARNESS CHECK:', 'OK' if ok else 'NO READING')
if ok:
    for a, b, name in ((c99, c98, 'c099 - c098 (rule 2)'), (c98, pre, 'c098 - c096 (rule 3, reported)'), (c99, pre, 'c099 - c096')):
        d = rr[a] - rr[b]; m, lo, hi = boot(d)
        print(f'{name}: {m:+.4f} [{lo:+.4f}, {hi:+.4f}]  W/L {(d > 0).sum()}/{(d < 0).sum()}')
    d = rr[c99] - rr[c98]; m, lo, hi = boot(d)
    print('RULE 2 VERDICT:', 'c099 does NOT replace c098 as Pick B' if hi < 0 else 'Pick B rule of D-2026-11-09-05 stands')
