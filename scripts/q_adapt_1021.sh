#!/usr/bin/env bash
# D-2026-10-20-18: after the 21 Oct reading, drop lean-DSWAP from the queue when lean-SWAPSUB reads < 1
# molecule-equivalent (its reading could only repeat gensub-c036). Order only; never submits; backs the queue up first.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) q_adapt_1021: $*" | tee -a "$LOG"; }
for i in $(seq 1 1440); do [ -s reports/val/read_1021.json ] && break; sleep 60; done
[ -s reports/val/read_1021.json ] || { say "no read_1021.json after 24 h"; exit 3; }
sleep 30
G=$(.venv/Scripts/python.exe -c "
import json
d = json.load(open('reports/val/read_1021.json'))
v = (d.get('lean_swapsub') or {}).get('molecule_equivalents')
print('' if v is None else v)")
[ -z "$G" ] && { say "lean_swapsub not read: queue unchanged"; exit 0; }
if .venv/Scripts/python.exe -c "import sys; sys.exit(0 if float('$G') < 1 else 1)"; then
  Q=reports/submit_queue.txt; ID=rhrhrhrhrh/enveda-exp002-probe-lean-gensub-dswap
  grep -q "^$ID|" "$Q" || { say "lean-DSWAP not in the queue"; exit 0; }
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_qadapt"
  grep -v "^$ID|" "$Q" > "$Q.qadapt.tmp" && mv "$Q.qadapt.tmp" "$Q"
  say "lean_swapsub $G < 1: lean-DSWAP removed (D-2026-10-20-18)"; cut -d'|' -f1 "$Q" | head -n 6 | tee -a "$LOG"
else
  say "lean_swapsub $G >= 1: lean-DSWAP stays"
fi
