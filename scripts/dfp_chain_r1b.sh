#!/usr/bin/env bash
# v2 of dfp_chain_r1.sh: wait for the Rafi TPU smoke; push r1 if the 8-chip phase reached step 150 or the smoke's
# phase 1 exited 0 (the smoke's evaluation uses an older evaluator, so training success alone is the gate).
set -u
cd "$(dirname "$0")/.." || exit 1
S=rafiurrahman01/enveda-exp002-dfp-tpu-smoke
bash scripts/dfp_wait.sh "$S" reports/val/dfp-tpu-smoke
LOG=$(ls reports/val/dfp-tpu-smoke/*.log 2>/dev/null | head -1)
if [ -z "$LOG" ] || ! { grep -q "phase 1 exit 0" "$LOG" || grep -q "step 150 bce" "$LOG"; }; then
  echo "$(date -u +%T) smoke not clean -> r1 NOT pushed"; exit 0
fi
echo "$(date -u +%T) smoke clean -> pushing r1"
kaggle kernels push -p EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r1 2>&1 | tail -1
sleep 60
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-v2-r1 reports/val/dfp-v2-r1
echo "$(date -u +%T) r1 done"
