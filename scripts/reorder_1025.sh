#!/usr/bin/env bash
# D-2026-10-24-15: at 2026-10-24T12:20Z (after the 12:00 / 12:05 appends) move the two network probes (lean-NET, lean-NETSW)
# to the head of the queue, keeping every other line in its order, so the Track-A measurements that gate the 26 Oct networking
# children (child-070 / 071 / 073 / 074) are scored on 25 Oct even if six lines compete for five slots. Never submits.
# Run once by the watchdog (run_chain.sh); a re-run after 00:00 UTC 25 Oct does nothing.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
target=$(date -u -d "2026-10-24T12:20:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 120; done
[ "$(date -u +%Y-%m-%d)" = 2026-10-24 ] || { echo "$(date -u +%FT%TZ) reorder_1025: too late (after 24 Oct UTC), nothing done" >> "$LOG"; exit 0; }
Q=reports/submit_queue.txt
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_reorder"
r=$(/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe - "$Q" <<'PY'
import sys
q = sys.argv[1]
lines = [l for l in open(q, encoding='utf-8').read().splitlines() if l.strip()]
head = [l for p in ('enveda-exp002-probe-lean-net|', 'enveda-exp002-probe-lean-netsw|') for l in lines if l.startswith(p)]
rest = [l for l in lines if l not in head]
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(head + rest) + ('\n' if lines else ''))
print(' / '.join(l.split('|')[0] for l in head + rest))
PY
)
echo "$(date -u +%FT%TZ) reorder_1025 (D-2026-10-24-15): queue now $r" >> "$LOG"
