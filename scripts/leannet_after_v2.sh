#!/usr/bin/env bash
# D-2026-10-23-12 / D-2026-10-24-02: smoke-check lean-NET v2 (Rafi CPU; pushed 23 Oct ~20:05 UTC, rule-mass fix) against the lean-DSWAP smoke,
# then append its queue line at the END of the queue only after 2026-10-24T12:00Z, so it can never take one of the five
# 24 Oct child slots (children inserted later go after the last c06x line, i.e. ahead of it). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) leannet: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
S=enveda-exp002-probe-lean-net
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-probe-lean-gensub-dswap \
  "RERUN False|lean-NET r2b ranker:|NET_APPLIED|LEAN_PROBE_APPLIED" \
  "exp002 PROBE lean-NET: candidates derived from confident test-set neighbours (molecular networking), r2b order, new keys only; read x127 vs 1.5 / 0.5 molecules (D-2026-10-23-12). Not a final pick." \
  || { say "lean-NET smoke failed"; exit 6; }
sed -i "s#^enveda-exp002-probe-lean-net|1|#enveda-exp002-probe-lean-net|2|#" reports/val/$S/queue_line.txt   # smoke_check writes v1; v2 is the fixed code
grep -q "^enveda-exp002-probe-lean-net|2|" reports/val/$S/queue_line.txt || { say "queue line is not v2"; exit 7; }
target=$(date -u -d "2026-10-24T12:00:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_leannet"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 10 | tee -a "$LOG"
