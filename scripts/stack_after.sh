#!/usr/bin/env bash
# D-2026-10-24-14: stacked networking children (child-064b r3 + network insert): child-073 (rules), child-074 (rules + SWAP).
# From 2026-10-24T12:30Z (after the 25 Oct children's smokes) push on Rafi's GPU and smoke-check; queue only after (a) the
# k4 full-size test passed (reports/val/<k4 slug>/codepath.json) and (b) child-070 was queued (lean-NET GO), so every
# networking child is scored on one day. Never submits. Run by the watchdog (run_chain.sh); restart-safe (push guard).
#   bash scripts/stack_after.sh <tag> <slug> <kernel dir> <k4 test slug> "<markers>" "<message>"
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
T=$1; S=$2; KD=$3; K4=$4; MK=$5; MSG=$6
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $T: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
target=$(date -u -d "2026-10-24T12:30:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
if needs_push_dir kaggle "$KD"; then
  for i in $(seq 1 60); do
    r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $r"
    sleep 600
  done
else say "restart guard: $S already pushed"; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c064b-c3sr3-r2b "$MK" "$MSG" \
  || { say "$S smoke failed"; exit 6; }
CP=reports/val/$K4/codepath.json
for i in $(seq 1 144); do
  [ -s "$CP" ] && break
  timeout 3000 .venv/Scripts/python.exe EXP/EXP002/harness/read_codepath.py >/dev/null 2>>tmp/chains/codepath_err.log
  [ -s "$CP" ] || sleep 600
done
P=$(.venv/Scripts/python.exe -c "import json; print(json.load(open('$CP')).get('passed'))" 2>/dev/null)
[ "$P" = True ] || { say "$K4 not passed ($P): $S not queued"; exit 0; }
Q=reports/submit_queue.txt; C70=enveda-exp002-c070-c060b-net-r2
c70in() { grep -q "^$C70|" "$Q" || grep -q "SUBMITTED $C70 " reports/daily_submit.log; }
for i in $(seq 1 2160); do
  c70in && break
  grep -q "c070: child-070 not queued\|c070: c070 smoke failed\|c070 chain stopped" "$LOG" && { say "child-070 not queued: $S not queued"; exit 0; }
  sleep 120
done
c70in || { say "child-070 not queued within 72 h: $S not queued"; exit 0; }
QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_$T"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 12 | tee -a "$LOG"
