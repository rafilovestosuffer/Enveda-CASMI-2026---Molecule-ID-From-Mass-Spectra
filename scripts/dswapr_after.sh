#!/usr/bin/env bash
# D-2026-10-23-06: smoke-check the lean-DSWAPR probe (Rafi CPU; pushed 23 Oct ~09:15 UTC) against the lean-DSWAP smoke,
# then append its queue line at the END of the queue only after 2026-10-24T12:00Z, so it can never take one of the five
# 24 Oct child slots (children inserted later go after the last c06x line, i.e. ahead of it). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) dswapr: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
S=enveda-exp002-probe-lean-gensub-dswapr
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-probe-lean-gensub-dswap \
  "RERUN False|SWAP generator: library|DSWAPR r2b ranker:|DSWAPR_RERANK|LEAN_PROBE_APPLIED" \
  "exp002 PROBE lean-DSWAPR: engine 1's generated candidates (config D + SWAP, D2 pre-selection) re-ordered by DreamsFP-v2 r2b; read vs lean-DSWAP 0.042 (D-2026-10-23-06). Not a final pick." \
  || { say "DSWAPR smoke failed"; exit 6; }
target=$(date -u -d "2026-10-24T12:00:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_dswapr"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 10 | tee -a "$LOG"
