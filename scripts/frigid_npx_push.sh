#!/usr/bin/env bash
# expA97 step 2: push the FRIGID NPX kernel on rhrh AFTER the child-032 / child-033 smokes got their GPU slots (they gate
# tomorrow's submissions; give up waiting after 3 h), retry every 10 min, then download status + aggregates + log.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 18); do
  grep -q "push tmp/c032_c028_arbiter_rhrh: Kernel version" reports/post_reset_push.log && grep -q "c033 pushed on" reports/post_reset_push.log && break
  sleep 600
done
v=""
for i in $(seq 1 36); do
  out=$(bash scripts/kg_rhrh.sh kernels push -p EXP/EXP002/frigid/kernel_npx 2>&1 | tail -2 | tr '\n' ' ')
  say "push frigid npx (rhrh): $out"
  case "$out" in *successfully*) v=1; break ;; esac
  sleep 600
done
[ -n "$v" ] || exit 2
K=rhrhrhrhrh/enveda-exp002-frigid-npx
for i in $(seq 1 120); do
  s=$(bash scripts/kg_rhrh.sh kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 300
done
D=reports/val/enveda-exp002-frigid-npx; mkdir -p "$D"
bash scripts/kg_rhrh.sh kernels output "$K" -p "$D" --file-pattern '(frigid_npx_status[.]json$|aggregate_statistics[.]json$|detailed_results[.]csv$|predictions[.]csv$|[.]log$)' -o >/dev/null 2>&1
say "frigid npx $(echo "$s" | grep -o 'KernelWorkerStatus.[A-Z]*'): $(cat "$D/frigid_npx_status.json" 2>/dev/null | tr -d '\n ' | cut -c1-400)"
exit 0
