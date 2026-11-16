#!/usr/bin/env bash
# expA215 child-100 whole-pipeline replay + N-1c LAM ladder (build_c100_replay.py) after the 21 Nov 2026 00:00 UTC reset on account 3. Measurement only, never queued or submitted. Prereg: reports/expA215_prereg_2026-11-16.md
# submitted. Restart-safe (lib_restart.sh guard), same pattern as c099rt_after_reset.sh.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c215: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
KD=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-c8d947/EXP/EXP002/kernels/c100_replay
K=inshaallah001/enveda-exp215-c100-replay
W="bash scripts/kg_in.sh"
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611210008 ]; do sleep 300; done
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
D=reports/val/expA215; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 1800 $W kernels output "$K" -p "$D" --file-pattern '(replay_results|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/replay_results/replay_scores.json" ] && break
  sleep 120
done
[ -s "$D/replay_results/replay_scores.json" ] && say "scores: $(head -c 600 "$D/replay_results/replay_scores.json" | tr '\n' ' ')" || say "no replay_scores.json"
