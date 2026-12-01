#!/usr/bin/env bash
# D-2026-12-01-14: wait for the child-147 / child-148 v2 commits (guard fallback), run the same commit gates as wait_c147.sh
# (E1 status line, [icegl2] line, genchild_check vs P144B, submit_gate) and, for each that passes, replace its v1 line in the
# main checkout's reports/submit_queue.txt by a v2 line at the same position (v1 stays queued if v2 fails). Never submits.
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
st() { timeout 120 kaggle kernels status "rafiurrahman01/$1" 2>&1 | tail -1; }
declare -A DONE
for i in $(seq 1 80); do
  for pair in c147v2:enveda-exp002-c147-icegl514-e1 c148v2:enveda-exp002-c148-icegl514-e1-ownq; do
    tag=${pair%%:*}; slug=${pair#*:}
    [ -n "${DONE[$tag]:-}" ] && continue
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
  [ -n "${DONE[c147v2]:-}" ] && [ -n "${DONE[c148v2]:-}" ] && break
  sleep 180
done
cp $MAIN/reports/submit_queue.txt $MAIN/reports/submit_queue.txt.bak_$(date -u +%Y%m%dT%H%M)_v2swap
for pair in c147v2:enveda-exp002-c147-icegl514-e1 c148v2:enveda-exp002-c148-icegl514-e1-ownq; do
  tag=${pair%%:*}; slug=${pair#*:}; D=reports/val/$tag; ok=1
  echo "=== $tag ${DONE[$tag]:-not finished}"
  case "${DONE[$tag]:-}" in *COMPLETE*) ;; *) ok=0 ;; esac
  e=$(grep -a -h -oE "E1 finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$e"
  [ -n "$e" ] || { echo "no E1 status line"; ok=0; }
  grep -a -h -oE "e1_guard[^,]{0,120}" $D/*.log 2>/dev/null | sort -u | head -3
  grep -a -h -oE "\[icegl2\][^\\\"]{0,600}" $D/*.log 2>/dev/null | sort -u | cut -c1-200
  r=$($PY scripts/genchild_check.py "$D" reports/val/p144b "${tag%v2}" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
  echo "$r" | cut -c1-300; case "$r" in OK*) ;; *) ok=0 ;; esac
  msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
  g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
  [ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
  if [ "$ok" = 1 ]; then
    $PY - "$MAIN/reports/submit_queue.txt" "rafiurrahman01/$slug" "rafiurrahman01/$slug|2|$WT/$D/submission.csv|$msg" <<'EOF'
import sys
q, key, new = sys.argv[1], sys.argv[2] + '|', sys.argv[3]
lines = open(q, encoding='utf-8').read().splitlines()
hit = [i for i, l in enumerate(lines) if l.startswith(key)]
if hit:
    lines[hit[0]] = new
    for i in reversed(hit[1:]):
        del lines[i]
else:
    lines.append(new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('QUEUE: v2 line in place of', len(hit), 'old line(s)')
EOF
  else
    echo "v2 NOT QUEUED $tag (v1 line kept)"
  fi
done
cut -c1-110 $MAIN/reports/submit_queue.txt
