#!/usr/bin/env bash
# Fast retry pusher for child-108 on account 1 (21 Nov 2026). The c108 chain retries only every 10 min, so when the c109
# commit (~20 min) frees its GPU session, other projects' gpu.cmd jobs can take it first. This loop waits until child-109
# (on account 1 or rhrh; c109b_chain.sh pushes it) has a running / queued / complete version (c109 has priority), then tries child-108 every 90 s.
# It pushes only when lib_restart.sh's guard says child-108 has no running / queued / complete version; the c108 chain then
# sees it, skips its own push and continues (status wait, checks, queue). Never queues or submits. Stops after 24 h.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) fastpush108: $*" | tee -a "$LOG"; }
K=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b/EXP/EXP002/kernels
FIRST=$K/enveda-exp002-c109-aprior-uniq
FIRST2=$K/rhrh-enveda-exp002-c109-aprior-uniq
KD=$K/enveda-exp002-c108-specw0
[ -s "$KD/kernel-metadata.json" ] && [ -s "$FIRST/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
end=$(( $(date +%s) + 24 * 3600 )); n=0
while [ "$(date +%s)" -lt "$end" ]; do
  needs_push_dir kaggle "$KD" || { say "child-108 has a running/queued/complete version; exiting"; exit 0; }
  if ! needs_push_dir kaggle "$FIRST" || ! needs_push_dir bash scripts/kg_rhrh.sh "$FIRST2"; then
    r=$(timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1)
    case "$r" in
      *successfully*) say "pushed child-108: $r"; exit 0 ;;
      *"session count"*) n=$((n + 1)); [ $((n % 20)) = 1 ] && say "child-108 refused (attempt $n): GPU session limit" ;;
      *) say "child-108 push error: $r" ;;
    esac
  fi
  sleep 90
done
say "24 h reached; exiting"
