#!/usr/bin/env bash
# D-2026-10-22-05: if the v5 lab says r2b ranks class-3 candidates better than D2 and child-060a smoked OK, smoke
# child-064a r3 (Rafi GPU) and replace child-063a r3 in the queue (if still unsubmitted; else insert after the c060/c062
# lines). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c064: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
J=reports/val/v5lab_rule.json
for i in $(seq 1 2880); do [ -s "$J" ] && break; sleep 120; done
[ -s "$J" ] || { say "no v5lab reading"; exit 3; }
grep -q '"r2b_ranker": true' "$J" || { say "v5lab: r2b is not the better class-3 ranker -> child-064 not smoked"; exit 0; }
for i in $(seq 1 1440); do
  [ -s reports/val/enveda-exp002-c060b-gluzdov-v18/queue_line.txt ] && break
  grep -q "c060b smoke failed\|no c060 variant passed" "$LOG" && { say "c060a failed: no child-064"; exit 4; }
  sleep 300
done
S=enveda-exp002-c064b-c3sr3-r2b
for i in $(seq 1 30); do
  r=$(kaggle kernels push -p EXP/EXP002/kernels/c064b_r3 2>&1 | tail -1)
  case "$r" in *successfully*) say "pushed $S"; break ;; esac
  say "push refused: $r"; sleep 600
done
SMOKE_WAIT_MIN=200 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|child-064 SWAP ranker r2b:|SWAP generator: library|C3_INSERT_APPLIED|N1_CHALLENGER_FINAL" \
  "exp002 child-064b r3 = child-060b (gluzdov v19 recipe) + class-3 insert at rank 3, SWAP products ranked by our DreamsFP-v2 r2b; D-2026-10-22-05" \
  || { say "c064 smoke failed"; exit 6; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c064"
.venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = open(q, encoding='utf-8').read().splitlines(); new = open(ql, encoding='utf-8').read().strip()
if any(l.startswith(new.split('|')[0] + '|') for l in lines):
    sys.exit(0)
i63 = [i for i, l in enumerate(lines) if 'c063b-c3sr3' in l.split('|')[0]]
if i63:
    old = lines[i63[0]]; lines[i63[0]] = new
    open('reports/submit_queue_hold_c063.txt', 'a', encoding='utf-8', newline='\n').write(old + '\n')
else:
    pos = max([i + 1 for i, l in enumerate(lines) if any(t in l.split('|')[0] for t in ('-c060', '-c062'))] or [0])
    lines.insert(pos, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
PY
say "queued $S"; cut -d'|' -f1 "$Q" | head -n 8 | tee -a "$LOG"
