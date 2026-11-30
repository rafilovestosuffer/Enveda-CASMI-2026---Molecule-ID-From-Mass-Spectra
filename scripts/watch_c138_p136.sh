#!/usr/bin/env bash
# 30 Nov 2026: waits for the commit runs of child-138 (account 1) and P136P / P136W (rhrh), downloads their outputs to
# reports/val/<tag>/ and prints one line per terminal state. Never queues or submits. No MSYS `timeout` (it hangs here under load).
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONUTF8=1 PYTHONIOENCODING=utf-8
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
declare -A K=( [c138]="kaggle|rafiurrahman01/enveda-exp002-c138-ps512-genmf-rank3" \
               [p136p]="bash scripts/kg_rhrh.sh|rhrhrhrhrh/enveda-exp002-p136p-vnewps" \
               [p136w]="bash scripts/kg_rhrh.sh|rhrhrhrhrh/enveda-exp002-p136w-vnewpswt" )
declare -A DONE=()
for i in $(seq 1 80); do
  for t in c138 p136p p136w; do
    [ -n "${DONE[$t]:-}" ] && continue
    W=${K[$t]%%|*}; KID=${K[$t]#*|}
    s=$($W kernels status "$KID" 2>&1 | tail -1)
    case "$s" in
      *COMPLETE*)
        D=$WT/reports/val/$t; mkdir -p "$D"
        $W kernels output "$KID" -p "$D" --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|^vt_lists[.]json$|[.]log$)' -o >/dev/null 2>&1
        echo "$t COMPLETE; files: $(ls "$D" | tr '\n' ' ')"; DONE[$t]=1 ;;
      *ERROR*|*CANCEL*) echo "$t FAILED: $s"; DONE[$t]=1 ;;
    esac
  done
  [ ${#DONE[@]} -eq 3 ] && exit 0
  sleep 180
done
echo "watch ended with ${#DONE[@]} of 3 done"
