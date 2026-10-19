#!/usr/bin/env bash
# 20 Oct: confirm the 00:04 UTC submitter run, then wait until all of today's submissions have a public score and run
# harness/read_1019.py (readings pre-registered in D-2026-10-17-05 (d), D-2026-10-17-09, D-2026-10-18-03 and D-2026-10-18-07). Read-only: never submits, never queues.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
C=enveda-CASMI26-molecule-id-mass-spectra
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
target=$(date -u -d 2026-10-20T00:20:00Z +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 60; done
count() {  # prints "n_today n_scored"
  timeout 120 kaggle competitions submissions -c $C --csv 2>/dev/null | .venv/Scripts/python.exe -c "
import sys, csv
rows = [r for r in csv.DictReader(sys.stdin) if r.get('date', '').startswith('2026-10-20')]
print(len(rows), sum(1 for r in rows if (r.get('publicScore') or '').strip() not in ('', 'None')))"
}
read -r n s <<< "$(count)"
say "20 Oct submitter check: ${n:-?} submitted today, ${s:-?} scored"
for i in $(seq 1 72); do              # up to 18 h
  read -r n s <<< "$(count)"
  [ -n "${n:-}" ] && [ "${n:-0}" -gt 0 ] && [ "$n" = "$s" ] && break
  sleep 900
done
say "20 Oct scores: ${s:-?}/${n:-?} scored; running read_1019.py"
.venv/Scripts/python.exe EXP/EXP002/harness/read_1019.py read_1020 > reports/val/read_1020.out 2>&1
say "read_1020 exit $?: $(tr -d '\n' < reports/val/read_1020.out | cut -c1-900)"
exit 0
