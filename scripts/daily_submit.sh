#!/usr/bin/env bash
# Hourly gated submitter (Windows Task Scheduler "EnvedaDailySubmit"; Rafi authorized 12 Oct 2026, "do whatever is best").
# Counts today's (UTC) submissions with the official CLI; while fewer than 5 (Kaggle limit; 2 until 17 Oct), pops the head of reports/submit_queue.txt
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
  n=$(timeout 120 kaggle competitions submissions -c $C --csv 2>reports/.cli_err.txt | sed -n '/^ref,/,$p' | $PY -c "
import sys, csv
rows = list(csv.DictReader(sys.stdin))
print(sum(1 for r in rows if r.get('date', '').startswith('$today')) if rows else '')" 2>/dev/null)
  [ -n "$n" ] && break
  sleep 60
done
[ -z "$n" ] && { echo "$(date -u +%FT%TZ) could not read submissions (3 tries)"; exit 0; }
while [ "$n" -lt 5 ] && [ -s "$Q" ]; do   # Kaggle allows 5/day; Rafi 17 Oct: "Everything is allowed. Do whatever it takes" (was 2)
  line=$(head -n 1 "$Q"); tail -n +2 "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  IFS='|' read -r K V F M <<< "$line"
  [ -z "$K" ] && continue
  if timeout 120 kaggle competitions submissions -c $C --csv 2>/dev/null | grep -qF -- "$M"; then
    echo "$(date -u +%FT%TZ) SKIP already submitted $K v$V"; continue
  fi
  case "$K" in */*) KID=$K ;; *) KID=rafiurrahman01/$K ;; esac   # "owner/slug" = kernel committed on that account
  KG=kaggle; [ "${KID%%/*}" = rhrhrhrhrh ] && KG="bash scripts/kg_rhrh.sh"   # team account submits its own kernels
  if $PY scripts/submit_gate.py --file "$F" --message "$M" --submissions-today "$n" 2>&1 | grep -q "GATE PASS"; then
    r=$(timeout 300 $KG competitions submit -c $C -k "$KID" -v "$V" -f submission.csv -m "$M" 2>&1 | grep -v "^Warning: Looks like you" | tail -1)   # 24 Oct: skip the CLI version warning (D-2026-10-24-04)
    case "$r" in
      *"submissions remaining"*|*uccessfully*)
        echo "$(date -u +%FT%TZ) SUBMITTED $K v$V | $r"
        n=$((n + 1)) ;;
      *)   # 17 Oct: a failed CLI submit (mobile internet) no longer drops the line: back to the head, retry next hour
        echo "$(date -u +%FT%TZ) SUBMIT ERROR $K v$V | $r -> line put back at the head; retry next hour"
        { echo "$line"; cat "$Q" 2>/dev/null; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
        break ;;
    esac
  else
    echo "$(date -u +%FT%TZ) GATE FAIL $K"; echo "$line" >> reports/submit_queue_failed.txt
  fi
done
# 24 Oct: a Kaggle "system error" fails a submission without using its slot; resubmit it once (D-2026-10-24-11)
timeout 900 /c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe scripts/resubmit_system_errors.py 2>&1 | grep -v "^Warning: Looks like"
exit 0
