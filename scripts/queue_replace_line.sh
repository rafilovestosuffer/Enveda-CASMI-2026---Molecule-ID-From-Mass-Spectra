#!/usr/bin/env bash
# Wait (up to TIMEOUT minutes) for a smoke's queue_line.txt, then REPLACE the queue line whose kernel id starts with OLD
# by it (same position; backup first). Never submits. Skips if the new kernel id is already queued or OLD is absent.
#   bash scripts/queue_replace_line.sh "<old kernel id prefix>" <queue_line.txt> [timeout_min]
set -u
cd "$(dirname "$0")/.." || exit 1
OLD=$1; QL=$2; TMO=${3:-240}
Q=reports/submit_queue.txt
for i in $(seq 1 "$TMO"); do [ -s "$QL" ] && break; sleep 60; done
[ -s "$QL" ] || { echo "$(date -u +%T) no queue line after $TMO min: $QL"; exit 3; }
ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { echo "$(date -u +%T) $ID already queued"; exit 0; }
grep -q "^$OLD" "$Q" || { echo "$(date -u +%T) old line not found: $OLD"; exit 4; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)"
awk -v a="$OLD" -v f="$QL" 'index($0, a) == 1 && !done {while ((getline l < f) > 0) print l; done=1; next} {print}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
echo "$(date -u +%T) replaced $OLD by $ID"; cut -d'|' -f1 "$Q" | head -n 12
