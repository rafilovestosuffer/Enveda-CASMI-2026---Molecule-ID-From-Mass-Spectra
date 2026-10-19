#!/usr/bin/env bash
# Wait for the Rafi TPU smoke; if its 8-chip phase exited 0, push the r1 training run (EXP/EXP002/dreamsfp) and fetch its
# small outputs when done. A failed smoke stops the chain (no TPU time spent on a broken path).
set -u
cd "$(dirname "$0")/.." || exit 1
S=rafiurrahman01/enveda-exp002-dfp-tpu-smoke
bash scripts/dfp_wait.sh "$S" reports/val/dfp-tpu-smoke
LOG=$(ls reports/val/dfp-tpu-smoke/*.log 2>/dev/null | head -1)
if [ -z "$LOG" ] || ! grep -q "phase 1 exit 0" "$LOG"; then
  echo "$(date -u +%T) smoke not clean -> r1 NOT pushed"; exit 0
fi
echo "$(date -u +%T) smoke clean -> pushing r1"
kaggle kernels push -p EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r1 2>&1 | tail -1
sleep 60
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-v2-r1 reports/val/dfp-v2-r1
echo "$(date -u +%T) r1 done"
