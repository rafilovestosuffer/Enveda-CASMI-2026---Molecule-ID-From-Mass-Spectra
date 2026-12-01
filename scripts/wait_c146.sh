#!/usr/bin/env bash
# D-2026-12-01-10 / -11: wait for the child-146 and child-145 commits (account 1), download outputs, run the commit gates
# (genchild_check vs P144B's commit, fusion status line, for child-145 also the own-prior qmap line, submit_gate) and append
# each child that passes to the main checkout's reports/submit_queue.txt (order: child-146, child-145). Never submits.
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
declare -A DONE
for i in $(seq 1 100); do
  for pair in c146:enveda-exp002-c146-icegl514-g2mpre c145:enveda-exp002-c145-icegl514-ownq; do
    tag=${pair%%:*}; slug=${pair#*:}
    [ -n "${DONE[$tag]:-}" ] && continue
    s=$(timeout 120 kaggle kernels status "rafiurrahman01/$slug" 2>&1 | tail -1)
    case "$s" in
      *COMPLETE*|*ERROR*|*CANCEL*)
        DONE[$tag]="$s"; echo "$(date -u +%FT%TZ) $tag: $s"
        D=reports/val/$tag; mkdir -p "$D"
        for try in 1 2 3; do
          timeout 600 kaggle kernels output "rafiurrahman01/$slug" -p "$D" \
            --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
          [ -s "$D/submission.csv" ] && break
          sleep 60
        done ;;
    esac
  done
  [ -n "${DONE[c146]:-}" ] && [ -n "${DONE[c145]:-}" ] && break
  sleep 180
done
for pair in c146:enveda-exp002-c146-icegl514-g2mpre c145:enveda-exp002-c145-icegl514-ownq; do
  tag=${pair%%:*}; slug=${pair#*:}; D=reports/val/$tag; ok=1
  echo "=== $tag ${DONE[$tag]:-not finished}"
  case "${DONE[$tag]:-}" in *COMPLETE*) ;; *) ok=0 ;; esac
  fl=$(grep -a -h -oE "ICE\+GL (finished|rerank_multi)[^\\\"]{0,120}" $D/*.log 2>/dev/null | sort -u)
  echo "$fl"; [ -n "$fl" ] || { echo "no fusion status line"; ok=0; }
  if [ "$tag" = c145 ]; then
    q=$(grep -a -h -oE "\[vt\] prior[^\\\"]{0,200}" $D/*.log 2>/dev/null | sort -u); echo "$q"
    echo "$q" | grep -q "vt_lp_own" || { echo "own prior line missing (fast commit may skip the tier; checked offline below)"; }
  fi
  r=$($PY scripts/genchild_check.py "$D" reports/val/p144b "$tag" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
  echo "$r" | cut -c1-400; case "$r" in OK*) ;; *) ok=0 ;; esac
  msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
  g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
  [ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
  if [ "$ok" = 1 ]; then
    if grep -q "^rafiurrahman01/$slug|" $MAIN/reports/submit_queue.txt 2>/dev/null; then echo "already queued"
    else echo "rafiurrahman01/$slug|1|$WT/$D/submission.csv|$msg" >> $MAIN/reports/submit_queue.txt; echo "QUEUED $tag"; fi
  else
    echo "NOT QUEUED $tag"
  fi
done
cut -c1-120 $MAIN/reports/submit_queue.txt
