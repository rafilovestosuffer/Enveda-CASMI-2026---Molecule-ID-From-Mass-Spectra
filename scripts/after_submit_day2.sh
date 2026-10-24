#!/usr/bin/env bash
# Read-only: wait until every non-ERROR submission of day DATE (UTC) has a public score, then run harness/read_1023.py -> OUT.
#   bash scripts/after_submit_day.sh 2026-10-23 read_1023
set -u
cd "$(dirname "$0")/.." || exit 1
DAY=$1; OUT=$2; LOG=reports/post_reset_push.log
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
target=$(date -u -d "${DAY}T00:20:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 120; done
count() {
  timeout 120 kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | sed -n '/^ref,/,$p' | .venv/Scripts/python.exe -c "
import sys, csv
rows = [r for r in csv.DictReader(sys.stdin) if r.get('date', '').startswith('$DAY') and 'ERROR' not in (r.get('status') or '')]   # 24 Oct: errored rows never get a score (D-2026-10-24-11)
print(len(rows), sum(1 for r in rows if (r.get('publicScore') or '').strip() not in ('', 'None')))"
}
n=0; s=0
for i in $(seq 1 96); do
  read -r n s <<< "$(count)"
  [ -n "${n:-}" ] && [ "${n:-0}" -gt 0 ] && [ "$n" = "$s" ] && [ "$(date -u +%s)" -gt $((target + 14400)) ] && break
  sleep 900
done
say "$DAY scores: ${s:-?}/${n:-?} scored; running read_1023.py -> $OUT"
.venv/Scripts/python.exe EXP/EXP002/harness/read_1023.py "$OUT" > "reports/val/$OUT.out" 2>&1
say "$OUT: $(tr -d '\n' < reports/val/$OUT.out | cut -c1-900)"
