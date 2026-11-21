#!/usr/bin/env bash
# Fast retry pusher for account 1 (rafiurrahman01), 22 Nov 2026: priority g1t probe (expA224, D-2026-11-22-01) -> child-108.
# Replaces fastpush_c108b.sh. g1t must run on account 1 (its generated-structure index is this account's private kernel
# output). Every 90 s it pushes the first kernel in ORDER that lib_restart.sh's guard says has no running / queued /
# complete version; the g1t and c108 chains then see the version and continue (status wait, checks, queue). Never queues
# or submits. Stops when both have a version or after 48 h.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) fastpush1g: $*" | tee -a "$LOG"; }
K=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b/EXP/EXP002/kernels
ORDER="enveda-exp002-probe-g1t-c106 enveda-exp002-c108-specw0"
for d in $ORDER; do [ -s "$K/$d/kernel-metadata.json" ] || { say "missing $K/$d"; exit 1; }; done
end=$(( $(date +%s) + 48 * 3600 )); n=0
while [ "$(date +%s)" -lt "$end" ]; do
  left=0
  for d in $ORDER; do
    KD="$K/$d"
    needs_push_dir kaggle "$KD" || continue
    left=$((left + 1))
    r=$(timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1)
    case "$r" in
      *successfully*) say "pushed $d: $r" ;;
      *"session count"*) n=$((n + 1)); [ $((n % 20)) = 1 ] && say "$d refused (attempt $n): GPU session limit" ;;
      *) say "$d push error: $r" ;;
    esac
    break   # one push attempt per round, in priority order
  done
  [ "$left" = 0 ] && { say "g1t and child-108 both have a running/queued/complete version; exiting"; exit 0; }
  sleep 90
done
say "48 h reached; exiting"
