#!/usr/bin/env bash
# child-028 e1gap_lock (D-2026-10-18-11): wait for the Rafi commit, check markers / rows, then put it in the queue right
# after the five 19 Oct lines (= first slot of 20 Oct). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
S=enveda-exp002-c028-c027-e1gaplock
for i in $(seq 1 150); do
  s=$(kaggle kernels status "rafiurrahman01/$S" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$S FAILED: $s"; exit 3 ;; esac
  sleep 120
done
D=reports/val/$S; mkdir -p "$D"
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 kaggle kernels output "rafiurrahman01/$S" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$S missing csv/log"; exit 4; }
for m in "E2R2_APPLIED" "v7c FRAG gap molecules" "child-028 E1 molecules scored"; do
  grep -q -- "$m" "$L" || { say "$S marker '$m' missing"; exit 5; }
done
grep -q "Traceback" "$L" && { say "$S Traceback in log"; exit 6; }
[ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$S rows != 400"; exit 7; }
echo "$S|1|$D/submission.csv|exp002 child-028 e1gap_lock = child-027 + E1 (timsTOF GLACIER) only for molecules GLACIER and ICEBERG cannot score; panels pooled +0.005; D-2026-10-18-11" > "$D/queue_line.txt"
.venv/Scripts/python.exe - <<'PY'
from pathlib import Path
q = Path('reports/submit_queue.txt')
lines = [l for l in q.read_text(encoding='utf-8').splitlines() if l.strip()]
ql = Path('reports/val/enveda-exp002-c028-c027-e1gaplock/queue_line.txt').read_text(encoding='utf-8').strip()
if not any('c028-c027-e1gaplock|' in l for l in lines):
    lines = lines[:5] + [ql] + lines[5:]
q.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('\n'.join(l.split('|')[0] for l in lines[:8]))
PY
say "$S smoke OK; queued as the first 20 Oct slot"
exit 0
