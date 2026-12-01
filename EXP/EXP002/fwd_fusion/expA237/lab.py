"""expA237 (D-2026-12-02-02): does the E1 weight optimum move when the base is stronger? Descriptive transfer check on the
dev half 'h180' only ('hold' is not read). Same panels, lists, base and re-rank as expA235 (fwd_hold_eval reused).

Strata: S1 = molecules where arm B (the block fusion, ice / gl 0.5 / 0.5) has the truth at rank 1; S0 = all others.
Per arm a: d1(a) = mean(rr_a - rr_B | S1), d0(a) = mean(rr_a - rr_B | S0). Reweighted estimate at base strength p:
  delta_p(a) = p * d1(a) + (1 - p) * d0(a)
for p in 0.30 .. 0.65 (panel B top-1 is ~0.30; the test pipeline's rank-1 rate is ~0.45-0.47 before the library guard, lower
on the guarded-off remainder). Bootstrap CIs resample molecules within each stratum. Assumes the per-stratum effects transfer;
it does not model a test-side difference in truth-in-list rate. Changes no queue line.
usage: python lab.py PANEL_ROOT OUT_JSON
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(root))
import fwd_hold_eval as E  # noqa: E402

ARMS = {'B': {'ice': 0.5, 'gl': 0.5},
        'E5': {'ice': 0.5, 'gl': 0.5, 'e1': 0.5},
        'W10': {'ice': 0.5, 'gl': 0.5, 'e1': 1.0},
        'W15': {'ice': 0.5, 'gl': 0.5, 'e1': 1.5},
        'W20': {'ice': 0.5, 'gl': 0.5, 'e1': 2.0},
        'W30': {'ice': 0.5, 'gl': 0.5, 'e1': 3.0}}
PS = [0.30, 0.35, 0.40, 0.45, 0.47, 0.50, 0.55, 0.60, 0.65]
B_BOOT = 5000

d = root / 'h180'
mols = pd.read_parquet(d / 'mols.parquet')
C = pd.read_parquet(d / 'cands.parquet')
mols = mols.sort_values('sel_rank').reset_index(drop=True) if 'sel_rank' in mols else mols.reset_index(drop=True)
counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)} if 'adduct_counts' in mols else {}
models = E.load_models(d, counts)
lists = E.build_lists(C, mols, models, 'prod', 'is_truth_taut')
for L in lists:
    if L['n']:
        L['base'] = 1.0 / (np.arange(L['n']) + 1.0)
rr = {a: E.evaluate(lists, w, 'within') for a, w in ARMS.items()}
s1 = rr['B'] == 1
s0 = ~s1
in_list = np.array([bool(L['n']) and bool(np.any(L['truth'])) for L in lists])
R = dict(n=len(lists), n_s1=int(s1.sum()), n_s0=int(s0.sum()), s0_truth_in_list=int((s0 & in_list).sum()),
         B_top1=float(s1.mean()), arms={})
rng = np.random.default_rng(0)
i1, i0 = np.flatnonzero(s1), np.flatnonzero(s0)
b1 = rng.integers(0, len(i1), (B_BOOT, len(i1)))
b0 = rng.integers(0, len(i0), (B_BOOT, len(i0)))
for a in ARMS:
    if a == 'B':
        continue
    dd = rr[a] - rr['B']
    d1, d0 = dd[s1].mean(), dd[s0].mean()
    bs1, bs0 = dd[i1][b1].mean(1), dd[i0][b0].mean(1)
    R['arms'][a] = dict(d1=float(d1), d0=float(d0), s1_losses=int((s1 & (rr[a] != 1)).sum()),
                        s0_wins=int((s0 & (rr[a] == 1)).sum()),
                        by_p={f'{p:.2f}': [float(p * d1 + (1 - p) * d0)] +
                              [float(x) for x in np.percentile(p * bs1 + (1 - p) * bs0, [2.5, 97.5])] for p in PS})
# paired comparisons W30 vs W15 and W30 vs E5 (same bootstrap draws)
for x, y in (('W30', 'W15'), ('W30', 'E5'), ('W15', 'E5')):
    dd = rr[x] - rr[y]
    d1, d0 = dd[s1].mean(), dd[s0].mean()
    bs1, bs0 = dd[i1][b1].mean(1), dd[i0][b0].mean(1)
    pstar = float(d0 / (d0 - d1)) if (d0 - d1) != 0 and d0 * d1 < 0 else None
    R[f'{x}_vs_{y}'] = dict(d1=float(d1), d0=float(d0), break_even_p=pstar,
                            by_p={f'{p:.2f}': [float(p * d1 + (1 - p) * d0)] +
                                  [float(v) for v in np.percentile(p * bs1 + (1 - p) * bs0, [2.5, 97.5])] for p in PS})
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ('n', 'n_s1', 'n_s0', 's0_truth_in_list', 'B_top1')}))
for a, v in R['arms'].items():
    print(f"{a:4s} d1 {v['d1']:+.4f} (S1 losses {v['s1_losses']})  d0 {v['d0']:+.4f} (S0 wins {v['s0_wins']})  "
          + '  '.join(f"p{p}: {v['by_p'][p][0]:+.4f}" for p in ('0.30', '0.47', '0.65')))
for k in ('W30_vs_W15', 'W30_vs_E5', 'W15_vs_E5'):
    v = R[k]
    print(k, f"d1 {v['d1']:+.4f} d0 {v['d0']:+.4f} break-even p {v['break_even_p']}",
          '  '.join(f"p{p}: {v['by_p'][p][0]:+.4f} [{v['by_p'][p][1]:+.4f}, {v['by_p'][p][2]:+.4f}]" for p in ('0.30', '0.47', '0.65')))
