#!/usr/bin/env bash
# D-2026-10-24-05: wait for lab v3 (shahedtheboss/enveda-exp002-netlab2, k4 CPU), fetch small outputs, log the reading
# (SWAP-on-network adopted iff recall gain over REAL >= +3 points and MRR not lower). Never submits.
# Launched by Task Scheduler (task EnvedaNetlab2); relaunch the task after a reboot if netlab2.json does not exist.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-netlab2 reports/val/netlab2 k4 > tmp/chains/netlab2_fetch.log 2>&1
r=$(.venv/Scripts/python.exe -c "
import json
try:
    print(json.dumps(json.load(open('reports/val/netlab2/dfp_out/netlab2.json'))['summary']))
except Exception as e:
    print('no netlab2.json:', repr(e)[:100])")
echo "$(date -u +%FT%TZ) netlab2 reading (D-2026-10-24-05): $r" >> "$LOG"
