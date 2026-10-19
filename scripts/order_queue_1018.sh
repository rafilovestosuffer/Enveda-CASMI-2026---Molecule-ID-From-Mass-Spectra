#!/usr/bin/env bash
# At 23:40 UTC 17 Oct (before the 00:04 UTC submitter run), reorder reports/submit_queue.txt by the 18 Oct priority list
# (D-2026-10-17-04 follow-up). Lines not in the list keep their relative order after the listed ones. Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
target=$(date -u -d 2026-10-17T23:40:00Z +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 60; done
cp "$Q" "tmp/submit_queue.bak_1017_2340"
.venv/Scripts/python.exe - <<'PY'
from pathlib import Path
q = Path('reports/submit_queue.txt')
lines = [l for l in q.read_text(encoding='utf-8').splitlines() if l.strip()]
prio = ['enveda-exp002-c040-c027-arbnoc-genr2', 'enveda-exp002-c042-c040-gend', 'enveda-exp002-c038-c027-arbnoc',
        'enveda-exp002-c029-c027-genr2', 'enveda-exp002-probe-final-c027-top1', 'enveda-exp002-probe-arbiter-top1']
# c042 (D measurement, D-2026-10-17-06) must share the day with c040; probe-arbiter drops to 19 Oct if all six exist
def rank(l):
    k = l.split('|')[0]
    for i, p in enumerate(prio):
        if p in k:
            return i
    return len(prio)
out = sorted(lines, key=rank)            # stable: unlisted lines keep their order at the end
q.write_text('\n'.join(out) + '\n', encoding='utf-8')
print('\n'.join(l.split('|')[0] for l in out))
PY
say "queue reordered for 18 Oct: $(cut -d'|' -f1 "$Q" | tr '\n' ' ')"
exit 0
