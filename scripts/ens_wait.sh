#!/usr/bin/env bash
# D-2026-10-23-01: wait for the r2b + r2c seed-ensemble CPU evaluation (rafiurrahman01/enveda-exp002-dfp-ev-ens-r2bc),
# fetch its small outputs (never .pt), apply ens_rule.py -> reports/val/dfp_ens_r2bc_rule.json. Never pushes or submits.
# Launch detached like chains_up.sh; relaunch after a reboot if reports/val/dfp_ens_r2bc_rule.json does not exist yet.
set -u
cd "$(dirname "$0")/.." || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
LOG=reports/post_reset_push.log
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-ev-ens-r2bc reports/val/dfp-ev-ens-r2bc > tmp/chains/ens_wait_fetch.log 2>&1
r=$(.venv/Scripts/python.exe EXP/EXP002/dreamsfp/ens_rule.py --dir reports/val/dfp-ev-ens-r2bc/dfp_out --name dfp_v2_ens_r2bc \
    --out reports/val/dfp_ens_r2bc_rule.json 2>&1 | tail -6 | tr '\n' ' ')
echo "$(date -u +%FT%TZ) ens_r2bc reading (D-2026-10-23-01): $r" >> "$LOG"
