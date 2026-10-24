#!/usr/bin/env bash
# D-2026-10-24-07 / -08: every 10 min (up to 14 h) run the code-path reader until t-leannet-full, t-c070 and t-c071 are
# all read; log each codepath.json once. Never queues, never submits. Launched by Task Scheduler (task EnvedaCodepath).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
for i in $(seq 1 84); do
  r=$(timeout 3000 .venv/Scripts/python.exe EXP/EXP002/harness/read_codepath.py 2>>tmp/chains/codepath_err.log | tail -1)
  for s in enveda-exp002-t-leannet-full enveda-exp002-t-c070-d2-full-k4 enveda-exp002-t-c071-d2-full-k4; do
    f=reports/val/$s/codepath.json
    if [ -s "$f" ] && ! grep -q "codepath $s:" "$LOG"; then
      echo "$(date -u +%FT%TZ) codepath $s: $(.venv/Scripts/python.exe -c "import json; d = json.load(open('$f')); print(json.dumps({k: d.get(k) for k in ('passed', 'wall_h', 'net', 'insert', 'netsw', 'diag', 'dummy', 'inconclusive')}))")" >> "$LOG"
    fi
  done
  n=$(ls reports/val/enveda-exp002-t-leannet-full/codepath.json reports/val/enveda-exp002-t-c070-d2-full-k4/codepath.json reports/val/enveda-exp002-t-c071-d2-full-k4/codepath.json 2>/dev/null | wc -l)
  [ "$n" = 3 ] && exit 0
  sleep 600
done
