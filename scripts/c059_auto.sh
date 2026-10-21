#!/usr/bin/env bash
# D-2026-10-20-15 automation: after the 21 Oct reading, pick child-059's variant from the lean probe readings
# (SWAPSUB / ISOSUB >= 1 molecule-equivalent), smoke it on the team account's GPU and put its queue line at the HEAD of
# the queue (first free slot = 22 Oct). Requires the CPU check run to have applied the insert cleanly. Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c059_auto: $*" | tee -a "$LOG"; }
CK=reports/val/enveda-exp002-c059-cpucheck
for i in $(seq 1 1440); do [ -s reports/val/read_1021.json ] && break; sleep 60; done
[ -s reports/val/read_1021.json ] || { say "no read_1021.json after 24 h"; exit 3; }
L=$(ls $CK/*.log 2>/dev/null | head -1)
if [ -z "$L" ] || ! grep -q "C3_INSERT_APPLIED" "$L" || grep -q "Traceback" "$L"; then say "CPU check not clean -> no smoke"; exit 4; fi
VAR=$(.venv/Scripts/python.exe -c "
import json
d = json.load(open('reports/val/read_1021.json'))
s = (d.get('lean_swapsub') or {}).get('molecule_equivalents', 0) or 0
i = (d.get('lean_isosub') or {}).get('molecule_equivalents', 0) or 0
print(('s' if s >= 1 else '') + ('i' if i >= 1 else ''))")
say "lean readings -> variant '${VAR:-none}'"
[ -z "$VAR" ] && { say "neither SWAP nor ISO reads >= 1 molecule-equivalent: no child-059 (D-2026-10-20-15)"; exit 0; }
case "$VAR" in si|s|i) ;; *) say "unexpected variant $VAR"; exit 5 ;; esac
SLUG=enveda-exp002-c059-c053-c027-c3$VAR
bash scripts/kg_rhrh.sh kernels push -p tmp/c059_c053_c027_c3${VAR}_rhrh 2>&1 | tail -1 | tee -a "$LOG"
bash scripts/smoke_check.sh rhrhrhrhrh "$SLUG" enveda-exp002-c053-c027-pcl "C3_INSERT_APPLIED|+ PubChemLite CC0" \
  "exp002 child-059 ($VAR) = c053-c027 + class-3 insert (best new-generator candidate by D2 at rank 2 for gated molecules, D-2026-10-20-15)" || { say "smoke failed"; exit 6; }
QL=reports/val/$SLUG/queue_line.txt
[ -s "$QL" ] || { say "no queue line"; exit 7; }
Q=reports/submit_queue.txt
ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c059"
{ cat "$QL"; cat "$Q"; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
say "queued $ID at the head"; cut -d'|' -f1 "$Q" | head -n 6 | tee -a "$LOG"
