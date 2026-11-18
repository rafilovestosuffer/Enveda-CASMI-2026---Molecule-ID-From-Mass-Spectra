#!/usr/bin/env bash
# expA215 early run on account 7 (mashrafeechowdhury, 30 GPU-h, D-2026-11-18-01). Same notebook as chain c215
# (EXP/EXP002/kernels/c100_replay, byte-identical copy in c100_replay_k7 with only the kernel id changed). Waits until
# account 7 can download the competition data (rules accepted on the website = Rafi's step), then: stops chain c215
# (account 3, armed for 21 Nov) so the replay is not run twice, pushes, polls, downloads to reports/val/expA215/.
# Gives up at 21 Nov 2026 00:00 UTC without acting (c215 then runs as planned). Measurement only, never queued or submitted.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c215k7: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/keep-working-ac73f5
KD=$WT/EXP/EXP002/kernels/c100_replay_k7
K=mashrafeechowdhury/enveda-exp215-c100-replay
W="bash $WT/scripts/kg_k7.sh"
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
T=tmp/chains/c215k7_probe; mkdir -p "$T"
n=0
while :; do
  [ "$(date -u +%Y%m%d%H%M)" -ge 202611210000 ] && { say "21 Nov reached without account-7 access; c215 (account 3) runs as planned"; exit 3; }
  rm -f "$T"/*
  timeout 120 $W competitions download -c enveda-CASMI26-molecule-id-mass-spectra -f sample_submission.csv -p "$T" >/dev/null 2>&1
  ls "$T" 2>/dev/null | grep -q . && break
  [ $((n % 12)) = 0 ] && say "account 7 has no competition access yet (rules not accepted)"
  n=$((n + 1)); sleep 900
done
rm -rf "$T"
say "account 7 has competition access"
if [ ! -e tmp/chains/c215.done ]; then
  p=$(cat tmp/chains/c215.pid 2>/dev/null)
  if [ -n "$p" ] && kill -0 "$p" 2>/dev/null; then
    for c in $(ps -ef | awk -v p="$p" '$3 == p {print $2}'); do kill "$c" 2>/dev/null; done
    sleep 5; kill "$p" 2>/dev/null
  fi
  echo "$(date -u +%FT%TZ) stopped by c215k7 (replay runs on account 7)" > tmp/chains/c215.done
  say "chain c215 stopped and marked done (account 3 keeps its quota)"
fi
if needs_push_dir $W "$KD"; then
  ok=""
  for i in $(seq 1 48); do
    r=$(timeout 600 $W kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1)
    case "$r" in *successfully*) say "pushed: $r"; ok=1; break ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($i): $r"
    sleep 900
  done
  [ -n "$ok" ] || { say "push failed after 12 h; re-arm c215 by deleting tmp/chains/c215.done"; exit 2; }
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
