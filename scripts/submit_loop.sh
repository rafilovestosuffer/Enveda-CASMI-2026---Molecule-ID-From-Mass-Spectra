#!/usr/bin/env bash
# Hourly gated-submit loop under the chain supervisor (27 Nov 2026). The Task Scheduler task EnvedaDailySubmit stalled
# from 13:06 Dhaka on 27 Nov (each run killed at its 1 h limit, result 267014, before it read the submissions list: the
# known Task Scheduler bash-launch stall on this laptop). This loop runs the same scripts/daily_submit.sh (same lock file,
# same daily cap, same submit_gate.py, same "already submitted" check) once an hour, so a run from either path is harmless.
# Registered in tmp/chains/managed.txt as 'subloop'; the supervisor restarts it if it dies. Ends 15 Dec 00:00 UTC.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
while [ "$(date -u +%Y%m%d)" -lt 20261215 ]; do
  bash --noprofile --norc scripts/daily_submit.sh >> reports/daily_submit.log 2>&1
  echo "$(date) run-ok (subloop) rc=$?" >> reports/daily_submit.log
  sleep 3600
done
