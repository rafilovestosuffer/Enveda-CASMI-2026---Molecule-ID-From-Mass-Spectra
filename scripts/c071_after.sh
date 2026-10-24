#!/usr/bin/env bash
# D-2026-10-24-08: child-071 (child-070 + SWAP products of the network parents, lab v3 expA157).
# (1) from 2026-10-24T03:20Z push it on Rafi's GPU and smoke-check it (code path only: the dummy test has no edges);
# (2) queue it only when (a) the k4 full-size test passed (reports/val/enveda-exp002-t-c071-d2-full-k4/codepath.json,
#     written by EXP/EXP002/harness/read_codepath.py) and (b) child-070 was queued (its own D-2026-10-24-03 gate on
#     read_1025 + the t-c070 code-path PASS of D-2026-10-24-07), so the pair is read c071 vs c070 on one day. Never submits.
# Launched by Task Scheduler (task EnvedaC071); relaunch after a reboot if no "c071: queued" / "not queued" line exists
# (check `kernels status` before re-pushing).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c071: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
target=$(date -u -d "2026-10-24T03:20:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
S=enveda-exp002-c071-c070-netswap-r2
if needs_push_dir kaggle EXP/EXP002/kernels/c071_c070_netswap_r2; then   # restart guard (D-2026-10-24-13)
  for i in $(seq 1 60); do
    r=$(kaggle kernels push -p EXP/EXP002/kernels/c071_c070_netswap_r2 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $r"
    sleep 600
  done
else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/kernels/c071_c070_netswap_r2 already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|lean-NET r2b ranker:|NET_APPLIED|NETSW_APPLIED|C070_INSERT|N1_CHALLENGER_FINAL" \
  "exp002 child-071 = child-070 + SWAP products of the network parents (lab v3), r2b order; D-2026-10-24-08" \
  || { say "c071 smoke failed"; exit 6; }
CP=reports/val/enveda-exp002-t-c071-d2-full-k4/codepath.json
for i in $(seq 1 720); do [ -s "$CP" ] && break; sleep 120; done
P=$(.venv/Scripts/python.exe -c "import json; print(json.load(open('$CP')).get('passed'))" 2>/dev/null)
[ "$P" = True ] || { say "t-c071 code-path test not passed ($P): child-071 not queued"; exit 0; }
Q=reports/submit_queue.txt; C70=enveda-exp002-c070-c060b-net-r2
c70in() { grep -q "^$C70|" "$Q" || grep -q "SUBMITTED $C70 " reports/daily_submit.log; }
for i in $(seq 1 2160); do
  c70in && break
  grep -q "c070: child-070 not queued\|c070: c070 smoke failed\|c070 chain stopped" "$LOG" && { say "child-070 not queued: child-071 not queued"; exit 0; }
  sleep 120
done
c70in || { say "child-070 not queued within 72 h: child-071 not queued"; exit 0; }
QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c071"
cat "$QL" >> "$Q"
say "queued $S after child-070 (end of queue)"; cut -d'|' -f1 "$Q" | head -n 10 | tee -a "$LOG"
