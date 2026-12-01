#!/usr/bin/env bash
# D-2026-12-01-17: when reports/val/c149/READY exists (child-149 commit gates passed), replace the P144B line of the main queue
# by child-149's line (in place). Gives up at 23:55 UTC (P144B then stays) or when wait_c149.sh reports NOT READY for c149.
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
R=$WT/reports/val/c149/READY
until [ -s "$R" ]; do
  grep -q "NOT READY c149" $WT/reports/val/wait_c149.out 2>/dev/null && { echo "$(date -u +%FT%TZ) c149 NOT READY: P144B stays"; exit 0; }
  [ "$(date -u +%H%M)" -ge 2355 ] && { echo "$(date -u +%FT%TZ) deadline: P144B stays"; exit 0; }
  sleep 120
done
cp $MAIN/reports/submit_queue.txt $MAIN/reports/submit_queue.txt.bak_$(date -u +%Y%m%dT%H%M)_c149swap
$PY - "$MAIN/reports/submit_queue.txt" "$(cat "$R")" <<'EOF'
import sys
q, new = sys.argv[1], sys.argv[2].strip()
lines = open(q, encoding='utf-8').read().splitlines()
hit = [i for i, l in enumerate(lines) if l.startswith('rafiurrahman01/enveda-exp002-p144b-icegl514|')]
assert not any(l.startswith(new.split('|')[0] + '|') for l in lines), 'c149 already queued'
lines = [l for i, l in enumerate(lines) if i not in hit]
k = next((i + 1 for i, l in enumerate(lines) if l.startswith('rafiurrahman01/enveda-exp002-c147-icegl514-e1|')), len(lines))
lines.insert(k, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('swapped: P144B lines removed', len(hit), '| c149 at position', k + 1)
EOF
cut -c1-100 $MAIN/reports/submit_queue.txt
