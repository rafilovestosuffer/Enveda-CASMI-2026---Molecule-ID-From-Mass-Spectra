#!/usr/bin/env bash
# expA97 step 1: push the FRIGID setup kernel on rhrh as soon as a GPU slot is free (retry every 10 min), wait,
# download status + logs (not the multi-GB bundle) into reports/val/enveda-exp002-frigid-setup/.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
v=""
for i in $(seq 1 36); do
  out=$(bash scripts/kg_rhrh.sh kernels push -p EXP/EXP002/frigid/kernel_setup 2>&1 | tail -2 | tr '\n' ' ')
  say "push frigid setup (rhrh): $out"
  case "$out" in *successfully*) v=1; break ;; esac
  sleep 600
done
[ -n "$v" ] || exit 2
K=rhrhrhrhrh/enveda-exp002-frigid-setup
for i in $(seq 1 120); do
  s=$(bash scripts/kg_rhrh.sh kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 300
done
D=reports/val/enveda-exp002-frigid-setup; mkdir -p "$D"
bash scripts/kg_rhrh.sh kernels output "$K" -p "$D" --file-pattern '(frigid_setup_status[.]json$|frigid_pip_freeze[.]txt$|aggregate_statistics[.]json$|[.]log$)' -o >/dev/null 2>&1
say "frigid setup $(echo "$s" | grep -o 'KernelWorkerStatus.[A-Z]*'): $(cat "$D/frigid_setup_status.json" 2>/dev/null | tr -d '\n ' | cut -c1-300)"
exit 0
