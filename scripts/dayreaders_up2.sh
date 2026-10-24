#!/usr/bin/env bash
# 24 Oct (D-2026-10-24-11): day readers on after_submit_day2.sh, which ignores ERROR rows (child-066's Kaggle system error
# would have held read_1024 for 24 h). Launched by Task Scheduler (task EnvedaDayReaders); relaunch after a reboot if
# read_1024.json / read_1025.json do not exist yet.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
run() { n=$1; shift; nohup "$@" > "tmp/chains/$n.log" 2>&1 & echo "$(date -u +%FT%TZ) dayreaders_up2: $n pid $!" >> reports/post_reset_push.log; }
[ -s reports/val/read_1024.json ] || run day1024 bash scripts/after_submit_day2.sh 2026-10-24 read_1024
[ -s reports/val/read_1025.json ] || run day1025 bash scripts/after_submit_day2.sh 2026-10-25 read_1025
wait
