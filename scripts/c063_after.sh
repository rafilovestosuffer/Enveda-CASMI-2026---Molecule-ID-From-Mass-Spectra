#!/usr/bin/env bash
# D-2026-10-22-03: after child-060a smoked OK, commit-smoke child-063a at rank 3 and rank 2 on the team GPU. Queue the
# rank-3 line right after the c060/c062 lines (lab prior, D-2026-10-21-05); the rank-2 line is written, not queued.
# Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c063: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
for i in $(seq 1 1440); do
  [ -s reports/val/enveda-exp002-c060b-gluzdov-v18/queue_line.txt ] && break
  grep -q "c060b smoke failed\|no c060 variant passed" "$LOG" && { say "c060a failed: no child-063"; exit 4; }
  sleep 300
done
[ -s reports/val/enveda-exp002-c060b-gluzdov-v18/queue_line.txt ] || { say "c060a never smoked"; exit 4; }
for r in 3 2; do
  for i in $(seq 1 30); do
    o=$(bash scripts/kg_rhrh.sh kernels push -p tmp/c063b_r${r}_rhrh 2>&1 | tail -1)
    case "$o" in *successfully*) say "pushed c063a r$r"; break ;; esac
    say "push refused (r$r): $o"; sleep 600
  done
done
Q=reports/submit_queue.txt
for r in 3 2; do
  S=enveda-exp002-c063b-c3sr$r
  SMOKE_WAIT_MIN=200 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c060b-gluzdov-v18 \
    "RERUN False|SWAP generator: library|C3_INSERT_APPLIED|N1_CHALLENGER_FINAL" \
    "exp002 child-063b r$r = child-060b (gluzdov v19 recipe) + class-3 insert at rank $r (best SWAP product by D2 for gated molecules); D-2026-10-22-03" \
    || { say "c063a r$r smoke failed"; continue; }
  [ "$r" = 3 ] || continue
  QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
  grep -q "^$ID|" "$Q" && continue
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c063"
  .venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = open(q, encoding='utf-8').read().splitlines(); new = open(ql, encoding='utf-8').read().strip()
pos = max([i + 1 for i, l in enumerate(lines) if any(t in l.split('|')[0] for t in ('-c060', '-c062'))] or [0])
lines.insert(pos, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
PY
  say "queued $ID"; cut -d'|' -f1 "$Q" | head -n 8 | tee -a "$LOG"
done
