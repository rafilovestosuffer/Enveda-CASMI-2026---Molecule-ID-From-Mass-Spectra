#!/usr/bin/env bash
# D-2026-10-20-19: when r1 frees Rafi's TPU, push r2b (two-phase TPU kernel), then fetch its small outputs.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) r2b_chain: $*" | tee -a "$LOG"; }
while true; do
  s=$(kaggle kernels status rafiurrahman01/enveda-exp002-dfp-v2-r1 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
sleep 60
for i in $(seq 1 30); do
  r=$(kaggle kernels push -p EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r2b 2>&1 | tail -1)
  case "$r" in *successfully*) say "r2b pushed"; break ;; esac
  say "r2b push refused: $r"; sleep 300
done
sleep 60
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-v2-r2b reports/val/dfp-v2-r2b
