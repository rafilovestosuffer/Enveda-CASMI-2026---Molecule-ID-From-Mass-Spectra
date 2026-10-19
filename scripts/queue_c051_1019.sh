#!/usr/bin/env bash
# D-2026-10-18-10 (amended): once child-051-all3's smoke is OK, put it third in the 19 Oct slots:
# c049, c050, c051-all3, child-047, pcdemote, then the probes (pcdis first). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
QL=reports/val/enveda-exp002-c051-all3/queue_line.txt
for i in $(seq 1 120); do
  grep -q "enveda-exp002-c051-all3 v[0-9]* smoke OK" "$LOG" && [ -s "$QL" ] && break
  grep -q "enveda-exp002-c051-all3 .*\(FAILED\|missing\|rows != 400\)" "$LOG" && { say "c051-all3 smoke failed: not queued"; exit 1; }
  sleep 60
done
[ -s "$QL" ] || { say "c051-all3 queue line never appeared: not queued"; exit 2; }
.venv/Scripts/python.exe - <<'PY'
from pathlib import Path
q = Path('reports/submit_queue.txt')
lines = [l for l in q.read_text(encoding='utf-8').splitlines() if l.strip()]
ql = Path('reports/val/enveda-exp002-c051-all3/queue_line.txt').read_text(encoding='utf-8').strip()
if not any('enveda-exp002-c051-all3|' in l for l in lines):
    lines.append(ql)
order = ['c049-spectraforge', 'c050-seyit-n1a', 'c051-all3', 'c047-c027-e2deep', 'probe-pcdemote-c027', 'probe-pcdis-c027']
rank = lambda l: next((i for i, k in enumerate(order) if k in l.split('|')[0]), len(order))
lines = sorted(lines, key=rank)
q.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('\n'.join(l.split('|')[0] for l in lines[:7]))
PY
say "queue for 19 Oct: $(cut -d'|' -f1 reports/submit_queue.txt | head -5 | tr '\n' ' ')"
exit 0
