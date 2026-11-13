#!/usr/bin/env bash
# expA214 child-099 whole-pipeline replay (build_c099_replay.py) after the 14 Nov 2026 00:00 UTC GPU reset: push on
# account 3 (inshaallah001), wait, download replay_results into reports/val/expA214/. A measurement only: never queued or
# submitted. Restart-safe (lib_restart.sh guard), same pattern as c099rt_after_reset.sh.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c214: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
KD=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-c8d947/EXP/EXP002/kernels/c099_replay
K=inshaallah001/enveda-exp214-c099-replay
W="bash scripts/kg_in.sh"
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611140008 ]; do sleep 300; done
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
for i in $(seq 1 720); do
  s=$(timeout 120 $W kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 60
done
say "$K status: $s"
D=reports/val/expA214; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 1800 $W kernels output "$K" -p "$D" --file-pattern '(replay_results|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/replay_results/replay_scores.json" ] && break
  sleep 120
done
[ -s "$D/replay_results/replay_scores.json" ] && say "scores: $(head -c 600 "$D/replay_results/replay_scores.json" | tr '\n' ' ')" || say "no replay_scores.json"
