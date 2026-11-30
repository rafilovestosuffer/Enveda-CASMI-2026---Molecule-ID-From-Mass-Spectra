#!/usr/bin/env bash
# 30 Nov 2026: exits (one notification) as soon as one of today's pending submissions has a score or an error; prints the
# scored ones. Official CLI only. usage: wait_scores.sh [max_minutes] [YYYY-MM-DD (default: today UTC)]
# 30 Nov: day argument; exits when a submission of that day leaves PENDING (scored or error), also if none existed at start.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
end=$(( $(date +%s) + ${1:-600} * 60 ))
DAY=${2:-$(date -u +%F)}; export DAY
snap() { kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | sed -n '/^ref,/,$p' | \
  /c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python -c "
import sys, csv, os
for r in csv.DictReader(sys.stdin):
    if r['date'].startswith(os.environ['DAY']): print(r['ref'], r['status'].split('.')[-1], r['publicScore'] or '-', r['description'][:60])"; }
s0=$(snap); d0=$(echo "$s0" | grep -v PENDING | grep -c .)
while [ "$(date +%s)" -lt "$end" ]; do
  sleep 300
  s=$(snap); [ -z "$s" ] && continue
  d=$(echo "$s" | grep -v PENDING | grep -c .)
  if [ "$d" -gt "$d0" ]; then echo "$(date -u +%T) $DAY done $d0 -> $d"; echo "$s"; exit 0; fi
done
echo "$(date -u +%T) no new score"; echo "$s"
