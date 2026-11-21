#!/usr/bin/env bash
# expA218 chain, wait-only variant (21 Nov 2026). Same as deep-research-better-score-02a488/scripts/c218_replay_after_reset.sh
# except that it never pushes: scripts/fastpush_acct1.sh (this worktree) pushes the kernel. The original push loop does not
# re-check lib_restart.sh's guard between attempts, so once the fast pusher had started the kernel it would have pushed a
# second version (double GPU hours). This chain waits until the kernel has a running / queued / complete version, then waits
# for completion and downloads replay_results/ to reports/val/expA218/ in the 02a488 worktree. Never queued or submitted.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c218: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488
KD=$WT/EXP/EXP002/kernels/c106_replay
K=rafiurrahman01/enveda-exp218-c106-replay
W="kaggle"
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
for i in $(seq 1 1440); do needs_push_dir $W "$KD" || break; sleep 120; done
if needs_push_dir $W "$KD"; then say "kernel never started within 48 h (fastpush1 gave up?)"; exit 2; fi
say "kernel exists (pushed by fastpush1); waiting for completion"
s=""
for i in $(seq 1 780); do
  s=$(timeout 120 $W kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 60
done
say "$K status: $s"
D=$WT/reports/val/expA218; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 1800 $W kernels output "$K" -p "$D" --file-pattern '(replay_results/.*|[.]log$|_audit[.]json)' -o >/dev/null 2>&1
  ls "$D"/replay_results/replay_ranks.csv >/dev/null 2>&1 && break
  sleep 120
done
ls "$D"/replay_results/replay_scores.json >/dev/null 2>&1 && say "scores downloaded to $D/replay_results" || say "no replay_scores.json"
