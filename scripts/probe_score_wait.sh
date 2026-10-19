#!/usr/bin/env bash
# Poll the official submission list every 15 min until the 17 Oct probes (and c027) are scored, then run
# harness/probe_read.py and log the reading (tiers per D-2026-10-16-05). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 96); do
  n=$(kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | grep -c "exp002 PROBE .*COMPLETE")
  p=$(kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | grep -c "PENDING")
  [ "$p" -eq 0 ] && break
  sleep 900
done
.venv/Scripts/python.exe EXP/EXP002/harness/probe_read.py > reports/val/probe_read.out 2>&1
say "probe scores: $(tr -d '\n ' < reports/val/probe_read.json | cut -c1-600)"
kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra 2>/dev/null | head -8 | cut -c1-40,240-300 >> "$LOG"
exit 0
