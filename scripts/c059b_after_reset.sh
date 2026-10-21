#!/usr/bin/env bash
# D-2026-10-21-05: after the weekly GPU quota reset (24 Oct 00:00 UTC), smoke child-059b (class-3 insert at rank 3) on the
# team account's GPU and put its queue line at the HEAD of the queue. Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c059b: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
target=$(date -u -d 2026-10-24T00:10:00Z +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
SLUG=enveda-exp002-c059-c053-c027-c3sr3
for i in $(seq 1 30); do
  r=$(bash scripts/kg_rhrh.sh kernels push -p tmp/c059_c053_c027_c3sr3_rhrh 2>&1 | tail -1)
  case "$r" in *successfully*) say "pushed $SLUG"; break ;; esac
  say "push refused: $r"; sleep 600
done
bash scripts/smoke_check.sh rhrhrhrhrh "$SLUG" enveda-exp002-c059-c053-c027-c3s "C3_INSERT_APPLIED|+ PubChemLite CC0" \
  "exp002 child-059b = c053-c027 + class-3 insert at rank 3 (best SWAP product by D2 for gated molecules, D-2026-10-21-05)" \
  || { say "smoke failed"; exit 6; }
QL=reports/val/$SLUG/queue_line.txt
[ -s "$QL" ] || { say "no queue line"; exit 7; }
Q=reports/submit_queue.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c059b"
{ cat "$QL"; cat "$Q"; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
say "queued $ID at the head"; cut -d'|' -f1 "$Q" | head -n 6 | tee -a "$LOG"
