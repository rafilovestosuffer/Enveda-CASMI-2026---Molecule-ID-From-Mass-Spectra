#!/usr/bin/env bash
# 23 Oct (D-2026-10-23-02): replaces c063_after.sh. D-2026-10-22-10 makes child-063b r3 (D2-ranked class-3 insert) the
# FALLBACK for the child-064b r3 slot ("c064b-r3 (or c063b-r3)"), but c063_after.sh queued c063b r3 as soon as its smoke
# passed on the team GPU, which (c064b waits behind three other Rafi GPU pushes) would put BOTH rank-3 lines into the
# 24 Oct slots and push child-065 to 25 Oct. This waits for child-064b's outcome first: c064b queued -> c063b is not
# smoked (no GPU used); c064b failed or not smoked -> smoke c063b r3 on the team GPU and queue it where c064b would have
# gone. The rank-2 line is not smoked (the k4 dry run covers its code path). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c063b: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
c64() { grep -E "^2026-1[0-2]-(2[4-9]|3[01])T[^ ]* c064: " "$LOG" 2>/dev/null; }   # only lines written from 24 Oct on
out=""
for i in $(seq 1 720); do                     # up to 60 h
  if c64 | grep -q "c064: queued enveda-exp002-c064b-c3sr3-r2b"; then out=ok; break; fi
  if c64 | grep -q "c064: c064 smoke failed\|c064: no child-064\|c064: v5lab: r2b is not\|c064: c060a failed\|c064: no v5lab reading\|c064: c060a never"; then out=fail; break; fi
  sleep 300
done
[ "$out" = ok ] && { say "child-064b r3 queued: c063b r3 not needed (no GPU used)"; exit 0; }
[ "$out" = fail ] || { say "no child-064b outcome after 60 h: c063b not smoked"; exit 3; }
[ -s reports/val/enveda-exp002-c060b-gluzdov-v18/queue_line.txt ] || { say "child-060b never smoked: no child-063b"; exit 4; }
say "child-064b r3 failed: smoking c063b r3 as its fallback"
for i in $(seq 1 30); do
  o=$(bash scripts/kg_rhrh.sh kernels push -p tmp/c063b_r3_rhrh 2>&1 | tail -1)
  case "$o" in *successfully*) say "pushed c063b r3"; break ;; esac
  say "push refused (r3): $o"; sleep 600
done
S=enveda-exp002-c063b-c3sr3
SMOKE_WAIT_MIN=200 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|SWAP generator: library|C3_INSERT_APPLIED|N1_CHALLENGER_FINAL" \
  "exp002 child-063b r3 = child-060b (gluzdov v19 recipe) + class-3 insert at rank 3 (best SWAP product by D2 for gated molecules); D-2026-10-22-03" \
  || { say "c063b r3 smoke failed"; exit 6; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c063b"
.venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = open(q, encoding='utf-8').read().splitlines(); new = open(ql, encoding='utf-8').read().strip()
pos = max([i + 1 for i, l in enumerate(lines) if any(t in l.split('|')[0] for t in ('-c060', '-c062'))] or [0])
lines.insert(pos, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
PY
say "queued $ID"; cut -d'|' -f1 "$Q" | head -n 8 | tee -a "$LOG"
