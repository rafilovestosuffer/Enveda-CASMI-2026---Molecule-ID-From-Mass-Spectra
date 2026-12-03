#!/usr/bin/env bash
# Supervisor chain 'c155' (D-2026-12-03-05): wait for the P154B commit (account 1), download outputs, check the analog
# channel and ICE+GL status lines + submit_gate, then append P154B to the main queue (same UTC day only). Never submits.
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI; Q=$MAIN/reports/submit_queue.txt
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
slug=enveda-exp002-c155-koz520-ownrank; D=reports/val/c155; mkdir -p $D
while [ "$(date -u +%Y%m%d%H)" -lt 2026120420 ]; do
  s=$(timeout 60 kaggle kernels status rafiurrahman01/$slug 2>&1 | tail -1); echo "$(date -u +%FT%TZ) $s"
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 300
done
case "$s" in *COMPLETE*) ;; *) echo "NOT COMPLETE -> not queued"; exit 0 ;; esac
for t in 1 2 3; do timeout 900 kaggle kernels output rafiurrahman01/$slug -p $D --file-pattern '(^submission[.]csv$|[.]log$|[.]json$)' -o >/dev/null 2>&1; [ -s $D/submission.csv ] && break; sleep 60; done
ok=1; [ -s $D/submission.csv ] || { echo "no submission.csv"; ok=0; }
grep -a -h -oE "ICE\+GL (finished|rerank_multi)[^\\\"]{0,100}" $D/*.log 2>/dev/null | sort -u | head -3
grep -a -h -iE "fpnet logits unavailable|analog] skipped" $D/*.log && { echo "analog channel did not run fully"; ok=0; }
grep -a -h -ioE "analog[^\\\"]{0,120}" $D/*.log 2>/dev/null | sort -u | head -6
msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
[ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
if [ $ok = 1 ] && [ "$(date -u +%Y%m%d)" -le 20261204 ]; then
  grep -q "^rafiurrahman01/$slug|" $Q || { echo "rafiurrahman01/$slug|1|$WT/$D/submission.csv|$msg" >> $Q; echo "QUEUED c155"; }
else echo "NOT QUEUED (ok=$ok)"; fi
exit 0
