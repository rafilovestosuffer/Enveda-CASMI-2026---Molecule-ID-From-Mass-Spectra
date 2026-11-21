#!/usr/bin/env bash
# expA223 watcher (21 Nov 2026): waits for rafiurrahman01/enveda-exp223-gen100m-index (CPU) to finish, then downloads only the
# small outputs (containment.json, truths_gen.csv, log) to reports/val/expA223/ in this worktree. gen_index.parquet stays on
# Kaggle (attached later as a kernel source). Restart-safe: re-running just re-polls and re-downloads.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) exp223: $*" | tee -a "$LOG"; }
K=rafiurrahman01/enveda-exp223-gen100m-index
D=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b/reports/val/expA223
mkdir -p "$D"
s=""
for i in $(seq 1 480); do
  s=$(timeout 120 kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "status: $s"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 900 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(containment[.]json|truths_gen[.]csv|[.]log)$' -o >/dev/null 2>&1
  [ -s "$D/containment.json" ] && break
  sleep 120
done
[ -s "$D/containment.json" ] && say "results downloaded to $D" || say "no containment.json (see the kernel log in $D)"
