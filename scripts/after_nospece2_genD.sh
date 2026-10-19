#!/usr/bin/env bash
# expA90 exact nospece2 clause: wait for rafiurrahman01/enveda-exp002-npx-nospece2-ccby-genD, download its output to
# reports/val/enveda-exp002-npx-nospece2-ccby-genD (gen_cfg_study.py uses it instead of the approximation when present).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
K=rafiurrahman01/enveda-exp002-npx-nospece2-ccby-genD; D=reports/val/enveda-exp002-npx-nospece2-ccby-genD
for i in $(seq 1 170); do
  s=$(kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "gen-npx $K FAILED: $s"; exit 1 ;; esac
  sleep 300
done
mkdir -p "$D"
kaggle kernels output "$K" -p "$D" -o >/dev/null 2>&1
say "gen-npx fetched $K: stage_cache $( [ -s "$D/npx/stage_cache/base.json" ] && echo yes || echo MISSING )"
exit 0
