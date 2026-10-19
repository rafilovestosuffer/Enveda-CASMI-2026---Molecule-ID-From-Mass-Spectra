#!/usr/bin/env bash
# Wait (up to TIMEOUT minutes) for a smoke's queue_line.txt, then insert it into reports/submit_queue.txt right after the
# first line that starts with AFTER (backup first). Never submits. Skips if the kernel id is already queued.
#   bash scripts/queue_insert_after.sh "<after line prefix>" <queue_line.txt> [timeout_min]
set -u
cd "$(dirname "$0")/.." || exit 1
AFTER=$1; QL=$2; TMO=${3:-240}
Q=reports/submit_queue.txt
for i in $(seq 1 "$TMO"); do [ -s "$QL" ] && break; sleep 60; done
[ -s "$QL" ] || { echo "$(date -u +%T) no queue line after $TMO min: $QL"; exit 3; }
ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { echo "$(date -u +%T) $ID already queued"; exit 0; }
grep -q "^$AFTER" "$Q" || { echo "$(date -u +%T) anchor not found: $AFTER"; exit 4; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)"
awk -v a="$AFTER" -v f="$QL" '{print} index($0, a) == 1 && !done {while ((getline l < f) > 0) print l; done=1}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
echo "$(date -u +%T) inserted $ID after $AFTER"; cut -d'|' -f1 "$Q" | head -n 10
