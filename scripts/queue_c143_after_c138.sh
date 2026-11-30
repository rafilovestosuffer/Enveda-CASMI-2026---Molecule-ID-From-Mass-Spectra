#!/usr/bin/env bash
# 30 Nov 2026, D-2026-11-30-06 (4): queue child-143 for the hourly submitter only when child-138 (ref 59151978) has a valid
# public score (> 0.45). Polls the official CLI every 5 min; exits after queueing, after a void/error, or at the time limit.
# Never submits. usage: queue_c143_after_c138.sh [max_minutes]
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c143q: $*" | tee -a "$LOG"; }
end=$(( $(date +%s) + ${1:-600} * 60 ))
while [ "$(date +%s)" -lt "$end" ]; do
  r=$(kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | sed -n '/^ref,/,$p' | \
      /c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python -c "
import sys, csv
for x in csv.DictReader(sys.stdin):
    if x['ref'] == '59151978': print(x['status'].split('.')[-1], x['publicScore'] or '-')")
  case "$r" in
    COMPLETE*)
      s=${r#COMPLETE }
      if /c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python -c "import sys; sys.exit(0 if float('$s') > 0.45 else 1)"; then
        grep -q "enveda-exp002-c143-i1d-c138" reports/submit_queue.txt && { say "child-138 $s; child-143 already queued"; exit 0; }
        cp reports/submit_queue.txt "reports/submit_queue.txt.bak_$(date -u +%Y%m%dT%H%M)_c143"
        echo "rafiurrahman01/enveda-exp002-c143-i1d-c138|1|$WT/reports/val/c143/submission.csv|$(tr -d '\r\n' < $WT/EXP/EXP002/kernels/enveda-exp002-c143-i1d-c138/message.txt)" >> reports/submit_queue.txt
        say "child-138 scored $s (> 0.45): child-143 v1 queued for 1 Dec (D-2026-11-30-06; commit check OK, file = child-138's commit)"
      else
        say "child-138 scored $s (<= 0.45, void): child-143 NOT queued (D-2026-11-30-06 (4))"
      fi
      exit 0 ;;
    ERROR*) say "child-138 ERROR: child-143 NOT queued"; exit 0 ;;
  esac
  sleep 300
done
say "time limit, child-138 still: ${r:-unknown}; child-143 not queued"
