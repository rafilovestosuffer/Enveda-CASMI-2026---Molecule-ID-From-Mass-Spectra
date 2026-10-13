#!/usr/bin/env bash
# Hourly gated submitter (Windows Task Scheduler "EnvedaDailySubmit"; Rafi authorized 12 Oct 2026, "do whatever is best").
# Counts today's (UTC) submissions with the official CLI; while fewer than 2, pops the head of reports/submit_queue.txt
# ("kernel-slug|version|csv|message"), runs submit_gate.py, submits the kernel version, logs, and removes the line.
# A gate failure moves the line to reports/submit_queue_failed.txt. Safe to run any number of times per day.
set -u
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:/mingw64/bin:$PATH"
cd "$(dirname "$0")/.." || exit 1
C=enveda-CASMI26-molecule-id-mass-spectra
Q=reports/submit_queue.txt
PY=.venv/Scripts/python
LOCK=reports/.daily_submit.lock
[ -e "$LOCK" ] && [ $(( $(date +%s) - $(stat -c %Y "$LOCK") )) -lt 3000 ] && exit 0
touch "$LOCK"; trap 'rm -f "$LOCK"' EXIT
today=$(date -u +%Y-%m-%d)
n=""
for try in 1 2 3; do   # mobile internet drops: retry before giving up for this hour
  n=$(timeout 120 kaggle competitions submissions -c $C --csv 2>reports/.cli_err.txt | $PY -c "
import sys, csv
rows = list(csv.DictReader(sys.stdin))
print(sum(1 for r in rows if r.get('date', '').startswith('$today')) if rows else '')" 2>/dev/null)
  [ -n "$n" ] && break
  sleep 60
done
[ -z "$n" ] && { echo "$(date -u +%FT%TZ) could not read submissions (3 tries)"; exit 0; }
while [ "$n" -lt 2 ] && [ -s "$Q" ]; do
  line=$(head -n 1 "$Q"); tail -n +2 "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  IFS='|' read -r K V F M <<< "$line"
  [ -z "$K" ] && continue
  if timeout 120 kaggle competitions submissions -c $C --csv 2>/dev/null | grep -qF -- "$M"; then
    echo "$(date -u +%FT%TZ) SKIP already submitted $K v$V"; continue
  fi
  if $PY scripts/submit_gate.py --file "$F" --message "$M" --submissions-today "$n" 2>&1 | grep -q "GATE PASS"; then
    r=$(timeout 300 kaggle competitions submit -c $C -k "rafiurrahman01/$K" -v "$V" -f submission.csv -m "$M" 2>&1 | tail -1)
    echo "$(date -u +%FT%TZ) SUBMITTED $K v$V | $r"
    n=$((n + 1))
  else
    echo "$(date -u +%FT%TZ) GATE FAIL $K"; echo "$line" >> reports/submit_queue_failed.txt
  fi
done
exit 0
