#!/usr/bin/env bash
# D-2026-10-22-09: after child-060a smoked OK, commit-smoke child-066 (v18 + generator D + SWAP ranked by engine 1, r2b
# pre-selection) on Rafi's GPU and queue it right after the c060 / c062 / c063 / c064 lines. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c066: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
for i in $(seq 1 1440); do
  [ -s reports/val/enveda-exp002-c060a-gluzdov-v18/queue_line.txt ] && break
  grep -q "c060a smoke failed\|no c060 variant passed" "$LOG" && { say "c060a failed: no child-066"; exit 4; }
  sleep 300
done
S=enveda-exp002-c066-c060a-dswap-r2b
for i in $(seq 1 60); do
  r=$(kaggle kernels push -p EXP/EXP002/kernels/c066_c060a_dswap_r2b 2>&1 | tail -1)
  case "$r" in *successfully*) say "pushed $S"; break ;; esac
  say "push refused: $r"; sleep 600
done
SMOKE_WAIT_MIN=220 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c060a-gluzdov-v18 \
  "RERUN False|child-066 SWAP ranker r2b:|SWAP generator: library|ANALOGUE_PARENTS active=30|N1_CHALLENGER_FINAL" \
  "exp002 child-066 = child-060a (gluzdov v18 fork) + engine-1 generator config D + SWAP products ranked by engine 1 (r2b pre-selection); lean-DSWAP 5.3 vs D 2.3 public molecules; D-2026-10-22-09" \
  || { say "c066 smoke failed"; exit 6; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c066"
.venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = open(q, encoding='utf-8').read().splitlines(); new = open(ql, encoding='utf-8').read().strip()
if not any(l.startswith(new.split('|')[0] + '|') for l in lines):
    pos = max([i + 1 for i, l in enumerate(lines) if any(t in l.split('|')[0] for t in ('-c060', '-c062', '-c063', '-c064'))] or [0])
    lines.insert(pos, new)
    open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
PY
say "queued $S"; cut -d'|' -f1 "$Q" | head -n 8 | tee -a "$LOG"
