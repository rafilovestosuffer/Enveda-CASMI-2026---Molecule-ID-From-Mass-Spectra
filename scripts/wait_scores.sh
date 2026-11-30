#!/usr/bin/env bash
# 30 Nov 2026: exits (one notification) as soon as one of today's pending submissions has a score or an error; prints the
# scored ones. Official CLI only. usage: wait_scores.sh [max_minutes]
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
end=$(( $(date +%s) + ${1:-600} * 60 ))
snap() { kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | sed -n '/^ref,/,$p' | \
  /c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python -c "
import sys, csv
for r in csv.DictReader(sys.stdin):
    if r['date'].startswith('2026-11-30'): print(r['ref'], r['status'].split('.')[-1], r['publicScore'] or '-', r['description'][:60])"; }
s0=$(snap); p0=$(echo "$s0" | grep -c PENDING)
while [ "$(date +%s)" -lt "$end" ]; do
  sleep 300
  s=$(snap); [ -z "$s" ] && continue
  p=$(echo "$s" | grep -c PENDING)
  if [ "$p" -lt "$p0" ]; then echo "$(date -u +%T) pending $p0 -> $p"; echo "$s"; exit 0; fi
done
echo "$(date -u +%T) no new score"; echo "$s"
