#!/usr/bin/env bash
# Supervisor chain 'c157' (D-2026-12-03-07): wait for the child-156 commit, download outputs, record whether the tier's
# 0.375 scorer resolved to x1own and whether submit_gate passes. NEVER queues (eligibility contingency only).
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37; MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=$MAIN/.venv/Scripts/python.exe; slug=enveda-exp002-c157-exp375-g2m-x1own; D=reports/val/c157; mkdir -p $D
# push when an account-1 GPU session is free (2-session cap); state file guards against a second push after a restart
P=$D/pushed.txt
while [ ! -s $P ] && [ "$(date -u +%Y%m%d%H)" -lt 2026120420 ]; do
  r=$(timeout 300 kaggle kernels push -p EXP/EXP002/kernels/$slug 2>&1 | tail -1); echo "$(date -u +%FT%TZ) push: $r"
  case "$r" in *successfully*) echo "$r" > $P ;; *) sleep 600 ;; esac
done
while [ "$(date -u +%Y%m%d%H)" -lt 2026120420 ]; do
  s=$(timeout 60 kaggle kernels status rafiurrahman01/$slug 2>&1 | tail -1); echo "$(date -u +%FT%TZ) $s"
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac; sleep 300
done
for t in 1 2 3; do timeout 900 kaggle kernels output rafiurrahman01/$slug -p $D --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1; [ -s $D/submission.csv ] && break; sleep 60; done
grep -a -h -oE "\[vt\] scorers[^\\\"]{0,400}" $D/*.log | head -2
grep -a -h -c "x1own-train" $D/*.log
msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -E "GATE (PASS|FAIL)")
echo "c157 check done (not queued by design)"
