#!/usr/bin/env bash
# Push the eval_ckpts CPU test on the team account as soon as a CPU slot frees, then fetch its small outputs.
set -u
cd "$(dirname "$0")/.." || exit 1
for i in $(seq 1 72); do
  r=$(bash scripts/kg_rhrh.sh kernels push -p EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-dfp-evck-test 2>&1 | tail -1)
  case "$r" in *successfully*) echo "$(date -u +%T) pushed"; break ;; esac
  sleep 300
done
sleep 60
bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-dfp-evck-test reports/val/dfp-evck-test rhrh
