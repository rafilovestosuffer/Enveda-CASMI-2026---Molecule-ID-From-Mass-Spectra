#!/usr/bin/env bash
# expA218 (D-2026-11-20-02): child-106 whole-pipeline replay with per-layer snapshots, pushed on account 1
# (rafiurrahman01) after the 21 Nov 2026 00:00 UTC GPU reset. Never queued or submitted.
# Downloads replay_results/ to reports/val/expA218/. Restart-safe (lib_restart.sh guard).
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
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611210010 ]; do sleep 300; done
if needs_push_dir $W "$KD"; then
  ok=""
  for i in $(seq 1 48); do
    r=$(timeout 600 $W kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1)
    case "$r" in *successfully*) say "pushed: $r"; ok=1; break ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($i): $r"
    sleep 900
  done
  [ -n "$ok" ] || { say "push failed after 12 h"; exit 2; }
fi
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
