#!/usr/bin/env bash
# Fast retry pusher for account 1 (rafiurrahman01), 21 Nov 2026. After the overnight reboot, the chains cprobe (probes
# R1/R2/R3P, D-2026-11-21-01) and c218 (expA218 replay, D-2026-11-20-02) found both account-1 GPU sessions taken by other
# projects' gpu.cmd jobs, which refill freed sessions within minutes; the chains retry only every 15 min.
# This loop tries every 90 s, in priority order probes -> replay, and pushes a kernel only when lib_restart.sh's guard says
# it has no running / queued / complete version. The chains then see RUNNING, skip their own push and continue (status
# wait, output checks, queue). It never queues or submits anything. Stops when all four kernels are pushed or after 12 h.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) fastpush1: $*" | tee -a "$LOG"; }
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488/EXP/EXP002/kernels
ORDER="probe_r1_c106 probe_r2_c106 probe_r3p_c106 c106_replay"
for d in $ORDER; do [ -s "$WT/$d/kernel-metadata.json" ] || { say "missing $WT/$d"; exit 1; }; done
end=$(( $(date +%s) + 12 * 3600 )); n=0
while [ "$(date +%s)" -lt "$end" ]; do
  left=0
  for d in $ORDER; do
    KD="$WT/$d"
    needs_push_dir kaggle "$KD" || continue
    left=$((left + 1))
    r=$(timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1)
    case "$r" in
      *successfully*) say "pushed $d: $r" ;;
      *"session count"*) n=$((n + 1)); [ $((n % 20)) = 1 ] && say "$d refused (attempt $n): GPU session limit"; break ;;
      *) say "$d push error: $r"; break ;;
    esac
  done
  [ "$left" = 0 ] && { say "all four account-1 kernels have a running/queued/complete version; exiting"; exit 0; }
  sleep 90
done
say "12 h reached; exiting"
