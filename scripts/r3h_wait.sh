#!/usr/bin/env bash
# D-2026-10-23-07: wait for the hard-negative recipe run r3h (team TPU), fetch small outputs (never .pt), log its
# in-kernel snapshot, the mechanism-check line, and the frozen-evaluator paired diff vs r2d (reading part 1).
# Never pushes or submits. Relaunch after a reboot if reports/val/dfp_v2_r3h_vs_r2d.json does not exist yet.
set -u
cd "$(dirname "$0")/.." || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
LOG=reports/post_reset_push.log
bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-dfp-v2-r3h reports/val/dfp-v2-r3h rhrh > tmp/chains/r3h_fetch.log 2>&1
chk=$(grep -o "hard negatives k=[^\"]*" reports/val/dfp-v2-r3h/*.log 2>/dev/null | head -1)
r=$(.venv/Scripts/python.exe - <<'PY'
import json, os, sys
sys.path.insert(0, 'EXP/EXP002/dreamsfp')
import analyze_eval as AE
d3, d2 = 'reports/val/dfp-v2-r3h/dfp_out', 'reports/val/dfp-v2-r2d/dfp_out'
a = AE.load(os.path.join(d2, 'dfp_v2_r2d_ev_eval_A+B+ours.parquet'))
b = AE.load(os.path.join(d3, 'dfp_v2_r3h_ev_eval_A+B+ours.parquet'))
key = ['q', 'qset', 'level', 'sid', 'pid']
same = a[key].sort_values('q').reset_index(drop=True).equals(b[key].sort_values('q').reset_index(drop=True))
r = AE.rule(a, b) if same else 'queries differ'
sm = json.load(open(os.path.join(d3, 'dfp_v2_r3h_ev_summary.json')))
out = dict(r3h_best_step=sm.get('best_step'), vs_r2d=r,
           part1_pass=bool(isinstance(r, dict) and r['mean_clean_diff'] >= -0.005))
json.dump(out, open('reports/val/dfp_v2_r3h_vs_r2d.json', 'w'), indent=1)
print(json.dumps({k: (v if k != 'vs_r2d' or not isinstance(v, dict) else {x: y for x, y in v.items() if x != 'per_set'}) for k, v in out.items()}))
PY
)
echo "$(date -u +%FT%TZ) r3h reading part 1 (D-2026-10-23-07): $chk | $r" >> "$LOG"
