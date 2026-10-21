#!/usr/bin/env bash
# D-2026-10-21-01 automation: smoke child-054-r1i (c053-c027 + PubChem list ordered by A+B+DreamsFP-v2 r1i) on the team
# account's GPU without taking the last quota minutes from child-059 (D-2026-10-20-15 has priority). A session started
# while the account is under 30 h runs to completion, so the r1i smoke is pushed only after child-059's smoke has
# started (or after c059_auto decided there is no child-059). Never queues, never submits: a slot needs rule (iii)
# (pcwin-r1i) first.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c054r1i: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
for i in $(seq 1 1800); do grep -q "c059_auto: lean readings" "$LOG" && break; sleep 60; done
grep -q "c059_auto: lean readings" "$LOG" || { say "no c059 decision after 30 h"; exit 3; }
V=$(grep "c059_auto: lean readings" "$LOG" | tail -1 | sed -n "s/.*variant '\([a-z]*\)'.*/\1/p")
if [ -n "$V" ] && [ "$V" != none ]; then
  S=rhrhrhrhrh/enveda-exp002-c059-c053-c027-c3$V
  for i in $(seq 1 600); do
    st=$(bash scripts/kg_rhrh.sh kernels status "$S" 2>&1 | tail -1)
    case "$st" in *RUNNING*|*COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
    sleep 60
  done
  say "child-059 ($V) status before r1i push: $st"
fi
bash scripts/kg_rhrh.sh kernels push -p tmp/c054_c053_c027_r1i_rhrh 2>&1 | tail -1 | tee -a "$LOG"
bash scripts/smoke_check.sh rhrhrhrhrh enveda-exp002-c054-c053-c027-r1i enveda-exp002-c053-c027-pcl "child-054 DreamsFP-v2|+ PubChemLite CC0" \
  "exp002 child-054-r1i = c053-c027 + PubChem list ordered by A+B+DreamsFP-v2 r1i (own TPU fine-tune), gates on A+B (D-2026-10-20-16, D-2026-10-21-01)" \
  || { say "smoke failed"; exit 6; }
say "smoke ok -> reports/val/enveda-exp002-c054-c053-c027-r1i/queue_line.txt (not queued; needs pcwin-r1i rule iii)"
