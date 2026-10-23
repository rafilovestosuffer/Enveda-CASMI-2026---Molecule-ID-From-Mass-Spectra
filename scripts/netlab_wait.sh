#!/usr/bin/env bash
# D-2026-10-24-01: wait for the relative-hidden NPX lab (rhrhrhrhrh/enveda-exp002-netlab, team CPU), fetch its small
# outputs, log the pre-registered reading (realistic recall gain >= +3 points -> Track A continues). Never submits.
# Relaunch after a reboot if reports/val/netlab/dfp_out/netlab.json does not exist yet.
set -u
cd "$(dirname "$0")/.." || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
LOG=reports/post_reset_push.log
bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-netlab reports/val/netlab rhrh > tmp/chains/netlab_fetch.log 2>&1
r=$(.venv/Scripts/python.exe -c "
import json
try:
    d = json.load(open('reports/val/netlab/dfp_out/netlab.json'))['summary']; print(json.dumps(d))
except Exception as e:
    print('no netlab.json:', repr(e)[:100])")
echo "$(date -u +%FT%TZ) netlab reading (D-2026-10-24-01): $r" >> "$LOG"
