#!/usr/bin/env bash
# D-2026-12-02-04: wait for the P153B (exp375 unchanged, control) and child-153 (exp375 + g2m) commits on account 1, download
# outputs, run the commit gates and append each that passes to the main checkout's reports/submit_queue.txt.
# Order in the queue: P153B, child-153 (paired same-day reading). Also re-adds child-144 (COMPLETE 1 Dec, checks OK) once.
# Never submits. Output: reports/val/wait_c153.out
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
Q=$MAIN/reports/submit_queue.txt
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
PAIRS="p153b:enveda-exp002-p153b-exp375 c153:enveda-exp002-c153-exp375-g2m"
declare -A DONE
for i in $(seq 1 110); do
  for pair in $PAIRS; do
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
  [ -n "${DONE[p153b]:-}" ] && [ -n "${DONE[c153]:-}" ] && break
  [ $((i % 10)) = 0 ] && echo "$(date -u +%FT%TZ) WAIT p153b=${DONE[p153b]:-run} c153=${DONE[c153]:-run}"
  sleep 180
done
for pair in $PAIRS; do
  tag=${pair%%:*}; slug=${pair#*:}; D=reports/val/$tag; ok=1
  echo "=== $tag ${DONE[$tag]:-not finished}"
  case "${DONE[$tag]:-}" in *COMPLETE*) ;; *) ok=0 ;; esac
  [ -s "$D/submission.csv" ] || { echo "no submission.csv"; ok=0; }
  fl=$(grep -a -h -oE "ICE\+GL (finished|rerank_multi)[^\\\"]{0,120}|[Ff]usion v2[^\\\"]{0,120}" $D/*.log 2>/dev/null | sort -u | head -5)
  echo "$fl"; [ -n "$fl" ] || echo "WARN no fusion status line found (pattern may differ in exp375; check the log by hand)"
  if [ "$tag" = c153 ]; then
    r=$($PY scripts/genchild_check.py "$D" reports/val/p153b "$tag" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
    echo "$r" | cut -c1-400; case "$r" in OK*) ;; *) ok=0 ;; esac
  fi
  msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
  g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
  [ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
  if [ "$ok" = 1 ]; then
    if grep -q "^rafiurrahman01/$slug|" $Q 2>/dev/null; then echo "already queued"
    else echo "rafiurrahman01/$slug|1|$WT/$D/submission.csv|$msg" >> $Q; echo "QUEUED $tag"; fi
  else
    echo "NOT QUEUED $tag"
  fi
done
cut -c1-120 $Q
