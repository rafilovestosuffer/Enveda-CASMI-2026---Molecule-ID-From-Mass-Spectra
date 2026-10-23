#!/usr/bin/env bash
# 24 Oct: relaunch the three day readers after the CLI-warning fix (D-2026-10-24-04). Launch detached like chains_up.sh.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
run() { n=$1; shift; nohup "$@" > "tmp/chains/$n.log" 2>&1 & echo "$(date -u +%FT%TZ) dayreaders_up: $n pid $!" >> reports/post_reset_push.log; }
run day1023 bash scripts/after_submit_day.sh 2026-10-23 read_1023
run day1024 bash scripts/after_submit_day.sh 2026-10-24 read_1024
run day1025 bash scripts/after_submit_day.sh 2026-10-25 read_1025
wait
