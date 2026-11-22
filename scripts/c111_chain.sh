#!/usr/bin/env bash
# child-111 chain (22 Nov 2026, D-2026-11-22-18): commit child-111 (goodpjw2008 0.501 + SPEC_W 0) on rhrh or account 1
# with dual_chain.sh (format check vs child-110's commit output: commit runs write the base's placeholder answers), then
# put child-111 in child-110's place in reports/submit_queue.txt and move the child-110 line to
# reports/submit_queue_hold_c110.txt (child-111 measures the same SPEC_W-0 edit on the newer public lineage). If child-110
# was already submitted, child-111 just stays where dual_chain.sh appended it. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/working-for-gold-b513d5
REF=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b/reports/val/c110
SLUG=enveda-exp002-c111-e180x-specw0
Q=reports/submit_queue.txt
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c111: $*" | tee -a "$LOG"; }
bash "$WT/scripts/dual_chain.sh" "$SLUG" "$REF" c111 "$WT"
rc=$?
[ "$rc" = 0 ] || { say "dual_chain exit $rc: no queue swap"; exit "$rc"; }
line=$(grep "/$SLUG|" "$Q" | tail -1)
[ -n "$line" ] || { say "child-111 not in the queue (already submitted?): no swap"; exit 0; }
c110=$(grep "/enveda-exp002-c110-c109-specw0|" "$Q" | head -1)
[ -n "$c110" ] || { say "child-110 line not in the queue: child-111 stays where it is"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c111swap"
echo "$c110" >> reports/submit_queue_hold_c110.txt
PYTHONIOENCODING=utf-8 /c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe - "$Q" "$SLUG" <<'EOF'
import sys
q, slug = sys.argv[1], sys.argv[2]
rows = open(q, encoding='utf-8').read().splitlines()
new = [r for r in rows if f'/{slug}|' in r][-1]
out = []
for r in rows:
    if f'/{slug}|' in r:
        continue
    out.append(new if '/enveda-exp002-c110-c109-specw0|' in r else r)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(out) + '\n')
EOF
say "queue swap: child-111 took child-110's place; child-110 -> reports/submit_queue_hold_c110.txt"
cut -d'|' -f1 "$Q" | tee -a "$LOG"
