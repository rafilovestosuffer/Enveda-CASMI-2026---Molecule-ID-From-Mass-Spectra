#!/usr/bin/env bash
# D-2026-12-01-13: push child-148 when an account-1 GPU slot frees (child-146 / child-147 finished), wait for the child-147 and
# child-148 commits, run the commit gates (E1 status line, [icegl2] line, genchild_check vs P144B, submit_gate) and append
# each child that passes to the main checkout's reports/submit_queue.txt (order child-147, child-148). Never submits.
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
st() { timeout 120 kaggle kernels status "rafiurrahman01/$1" 2>&1 | tail -1; }
pushed148=0
for i in $(seq 1 60); do        # up to 3 h for a free slot
  s146=$(st enveda-exp002-c146-icegl514-g2mpre); s147=$(st enveda-exp002-c147-icegl514-e1)
  case "$s146$s147" in *COMPLETE*|*ERROR*|*CANCEL*)
    r=$(cd EXP/EXP002/kernels && timeout 600 kaggle kernels push -p enveda-exp002-c148-icegl514-e1-ownq 2>&1 | grep -v Warning | tail -1)
    echo "$(date -u +%FT%TZ) push c148: $r"; echo "$(date -u +%FT%TZ) c148: pushed ($r)" >> $MAIN/reports/post_reset_push.log
    case "$r" in *successfully*) pushed148=1 ;; esac
    break ;;
  esac
  sleep 180
done
declare -A DONE
for i in $(seq 1 100); do
  for pair in c147:enveda-exp002-c147-icegl514-e1 c148:enveda-exp002-c148-icegl514-e1-ownq; do
    tag=${pair%%:*}; slug=${pair#*:}
    [ -n "${DONE[$tag]:-}" ] && continue
    [ "$tag" = c148 ] && [ "$pushed148" = 0 ] && { DONE[c148]="not pushed"; continue; }
    s=$(st "$slug")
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
  [ -n "${DONE[c147]:-}" ] && [ -n "${DONE[c148]:-}" ] && break
  sleep 180
done
for pair in c147:enveda-exp002-c147-icegl514-e1 c148:enveda-exp002-c148-icegl514-e1-ownq; do
  tag=${pair%%:*}; slug=${pair#*:}; D=reports/val/$tag; ok=1
  echo "=== $tag ${DONE[$tag]:-not finished}"
  case "${DONE[$tag]:-}" in *COMPLETE*) ;; *) ok=0 ;; esac
  e=$(grep -a -h -oE "E1 finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$e"
  [ -n "$e" ] || { echo "no E1 status line"; ok=0; }
  grep -a -h -oE "\[icegl2\][^\\\"]{0,600}" $D/*.log 2>/dev/null | sort -u | cut -c1-700
  r=$($PY scripts/genchild_check.py "$D" reports/val/p144b "$tag" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
  echo "$r" | cut -c1-300; case "$r" in OK*) ;; *) ok=0 ;; esac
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
cut -c1-110 $MAIN/reports/submit_queue.txt
