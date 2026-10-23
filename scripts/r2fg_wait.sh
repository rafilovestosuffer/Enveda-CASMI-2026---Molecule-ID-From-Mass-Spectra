#!/usr/bin/env bash
# D-2026-10-23-04: wait for the r2f / r2g seeds (Rafi TPU), fetch small outputs (never .pt), read each seed with
# select_snapshot.py --single -> reports/val/dfp_v2_r2{f,g}_rule.json. Never pushes or submits. Relaunch after a reboot
# if those rule files do not exist yet.
set -u
cd "$(dirname "$0")/.." || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
LOG=reports/post_reset_push.log
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-v2-r2fg reports/val/dfp-v2-r2fg > tmp/chains/r2fg_fetch.log 2>&1
for s in r2f r2g; do
  r=$(.venv/Scripts/python.exe EXP/EXP002/dreamsfp/select_snapshot.py --dirs reports/val/dfp-v2-r2fg/dfp_out --prefix dfp_v2_${s}_ev \
      --single dfp_v2_${s}_ev --out reports/val/dfp_v2_${s}_rule.json 2>&1 | tail -4 | tr '\n' ' ')
  echo "$(date -u +%FT%TZ) $s reading (D-2026-10-23-04): $r" >> "$LOG"
done
