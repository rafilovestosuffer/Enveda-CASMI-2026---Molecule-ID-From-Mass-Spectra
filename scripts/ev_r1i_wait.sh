#!/usr/bin/env bash
# D-2026-10-20-16: wait for the five r1i CPU eval kernels (team account), fetch their small outputs, then apply the
# snapshot choice + rule (i) + (ii) with select_snapshot.py -> reports/val/dfp_v2_r1i_rule.json. Never pushes or submits.
set -u
cd "$(dirname "$0")/.." || exit 1
for g in a b c d e; do
  bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-dfp-ev-r1i-$g reports/val/dfp-ev-r1i-$g rhrh > reports/val/dfp-ev-r1i-$g.wait.log 2>&1 &
done
wait
DIRS=$(ls -d reports/val/dfp-ev-r1i-?/dfp_out 2>/dev/null | paste -sd, -)
.venv/Scripts/python.exe EXP/EXP002/dreamsfp/select_snapshot.py --dirs "$DIRS" --prefix dfp_v2_r1i_ev --out reports/val/dfp_v2_r1i_rule.json
