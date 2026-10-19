#!/usr/bin/env bash
# CPU debug copy: wait for rhrhrhrhrh/enveda-exp002-frigid-npx-cpu (latest version), download status, aggregates, results, log (UTF-8 mode:
# the Kaggle CLI otherwise writes a 0-byte log on Windows).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
K=rhrhrhrhrh/enveda-exp002-frigid-npx-cpu; D=reports/val/enveda-exp002-frigid-npx-cpu
for i in $(seq 1 120); do
  s=$(bash scripts/kg_rhrh.sh kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
mkdir -p "$D"
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 bash scripts/kg_rhrh.sh kernels output "$K" -p "$D" --file-pattern '(frigid_npx_status[.]json$|aggregate_statistics[.]json$|detailed_results[.]csv$|predictions[.]csv$|[.]log$)' -o >/dev/null 2>&1
say "frigid npx CPU $(echo "$s" | grep -o 'KernelWorkerStatus.[A-Z]*'): $(cat "$D/frigid_npx_status.json" 2>/dev/null | tr -d '\n ' | cut -c1-500)"
exit 0
