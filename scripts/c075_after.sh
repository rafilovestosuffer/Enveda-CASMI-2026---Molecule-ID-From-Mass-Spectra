#!/usr/bin/env bash
# D-2026-10-24-16: child-075 (child-066 + class-3 routing). (1) push the k4 full-size test t-c075 when a k4 GPU slot frees;
# (2) from 2026-10-24T12:30Z push child-075 on Rafi's GPU and smoke-check it; (3) queue it only when the k4 test passed
# (codepath.json, kind c075) and read_1024 holds a child-066 score (its reading is vs child-066). Never submits.
# Run by the watchdog (run_chain.sh); restart-safe (push guards).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c075: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
K4D=tmp/k4_t_c075_d2_full; K4S=enveda-exp002-t-c075-d2-full-k4
if needs_push_dir bash scripts/kg_k4.sh "$K4D"; then
  for i in $(seq 1 72); do
    r=$(bash scripts/kg_k4.sh kernels push -p "$K4D" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed k4 test $K4S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "k4 test push refused: $r"
    sleep 600
  done
else say "restart guard: $K4S already pushed"; fi
target=$(date -u -d "2026-10-24T12:30:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
S=enveda-exp002-c075-c066-route-r1; KD=EXP/EXP002/kernels/c075_c066_route_r1
if needs_push_dir kaggle "$KD"; then
  for i in $(seq 1 60); do
    r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $r"
    sleep 600
  done
else say "restart guard: $S already pushed"; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c066-c060b-swap-r2b \
  "RERUN False|SWAP generator|C075_ROUTE|N1_CHALLENGER_FINAL" \
  "exp002 child-075 = child-066 + class-3 routing: gated molecules get engine 1's own (ICE / GLACIER-reranked) list first; D-2026-10-24-16" \
  || { say "$S smoke failed"; exit 6; }
CP=reports/val/$K4S/codepath.json
for i in $(seq 1 144); do
  [ -s "$CP" ] && break
  timeout 3000 .venv/Scripts/python.exe EXP/EXP002/harness/read_codepath.py >/dev/null 2>>tmp/chains/codepath_err.log
  [ -s "$CP" ] || sleep 600
done
P=$(.venv/Scripts/python.exe -c "import json; print(json.load(open('$CP')).get('passed'))" 2>/dev/null)
[ "$P" = True ] || { say "$K4S not passed ($P): $S not queued"; exit 0; }
J=reports/val/read_1024.json
for i in $(seq 1 720); do [ -s "$J" ] && break; sleep 120; done
c66=$(.venv/Scripts/python.exe -c "import json; print('yes' if json.load(open('$J')).get('scores', {}).get('c066') is not None else 'no')" 2>/dev/null)
[ "$c66" = yes ] || { say "read_1024 has no child-066 score: $S not queued"; exit 0; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c075"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 12 | tee -a "$LOG"
