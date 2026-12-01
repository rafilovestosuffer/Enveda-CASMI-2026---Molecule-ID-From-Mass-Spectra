#!/usr/bin/env bash
# D-2026-12-01-20: push child-149 v2 / child-150 v2 (E1 before ICE / GL) when account-1 GPU slots are free (child-150 v2 only
# after its own v1 commit has ended), wait for both commits, run the commit gates (E1 line, ICE+GL line with ice > 0 and gl > 0,
# [icegl2] line, genchild_check vs P144B, submit_gate), write reports/val/<tag>/READY on pass, and for child-149 replace the P144B
# line of the main queue (D-2026-12-01-17) before 23:55 UTC. child-150 is never queued here (3 Dec, needs the 2 Dec reading).
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
st() { timeout 120 kaggle kernels status "rafiurrahman01/$1" 2>&1 | tail -1; }
fin() { case "$1" in *COMPLETE*|*ERROR*|*CANCEL*) return 0 ;; *) return 1 ;; esac; }
S147=enveda-exp002-c147-icegl514-e1; S149=enveda-exp002-c149-icegl514-e1w3; S150=enveda-exp002-c150-icegl514-e1w3-ownq
declare -A PUSHED
for i in $(seq 1 60); do
  a=$(st $S147); b=$(st $S150)
  run=0; fin "$a" || run=$((run+1)); fin "$b" || run=$((run+1))
  for tag in c149 c150; do
    [ -n "${PUSHED[$tag]:-}" ] && continue
    [ "$run" -lt 2 ] || continue
    if [ "$tag" = c149 ]; then slug=$S149; else slug=$S150; fin "$b" || continue; fi
    r=$(cd EXP/EXP002/kernels && timeout 600 kaggle kernels push -p "$slug" 2>&1 | grep -v Warning | tail -1)
    echo "$(date -u +%FT%TZ) push $tag v2: $r"; echo "$(date -u +%FT%TZ) $tag v2 (D-2026-12-01-20): $r" >> $MAIN/reports/post_reset_push.log
    case "$r" in *"version 2 successfully"*) PUSHED[$tag]=1; run=$((run+1)) ;; esac
  done
  [ -n "${PUSHED[c149]:-}" ] && [ -n "${PUSHED[c150]:-}" ] && break
  sleep 120
done
declare -A DONE
for i in $(seq 1 60); do
  for tag in c149 c150; do
    [ -n "${DONE[$tag]:-}" ] && continue
    [ -n "${PUSHED[$tag]:-}" ] || { DONE[$tag]="not pushed"; continue; }
    if [ "$tag" = c149 ]; then slug=$S149; else slug=$S150; fi
    s=$(st "$slug")
    if fin "$s"; then
      DONE[$tag]="$s"; echo "$(date -u +%FT%TZ) $tag v2: $s"
      D=reports/val/${tag}v2; mkdir -p "$D"
      for try in 1 2 3; do
        timeout 600 kaggle kernels output "rafiurrahman01/$slug" -p "$D" \
          --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
        [ -s "$D/submission.csv" ] && break
        sleep 60
      done
      ok=1
      case "$s" in *COMPLETE*) ;; *) ok=0 ;; esac
      e=$(grep -a -h -oE "E1 finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$e"; [ -n "$e" ] || { echo "no E1 line"; ok=0; }
      ig=$(grep -a -h -oE "ICE\+GL finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$ig"
      echo "$ig" | grep -qE "ice=[1-9][0-9]*, gl=[1-9]" || { echo "ICE / GL did not both run after E1"; ok=0; }
      grep -a -h -oE "\[icegl2\][^\\\"]{0,600}" $D/*.log 2>/dev/null | sort -u | cut -c1-160
      r=$($PY scripts/genchild_check.py "$D" reports/val/p144b "$tag" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
      echo "$r" | cut -c1-200; case "$r" in OK*) ;; *) ok=0 ;; esac
      msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
      g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
      [ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
      if [ "$ok" = 1 ]; then
        echo "rafiurrahman01/$slug|2|$WT/$D/submission.csv|$msg" > "$D/READY"; echo "READY $tag v2"
      else
        echo "NOT READY $tag v2"
      fi
    fi
  done
  [ -n "${DONE[c149]:-}" ] && [ -n "${DONE[c150]:-}" ] && break
  sleep 120
done
R=$WT/reports/val/c149v2/READY
if [ -s "$R" ] && [ "$(date -u +%H%M)" -lt 2355 ]; then
  cp $MAIN/reports/submit_queue.txt $MAIN/reports/submit_queue.txt.bak_$(date -u +%Y%m%dT%H%M)_c149swap
  $PY - "$MAIN/reports/submit_queue.txt" "$(cat "$R")" <<'EOF'
import sys
q, new = sys.argv[1], sys.argv[2].strip()
lines = open(q, encoding='utf-8').read().splitlines()
assert not any(l.startswith(new.split('|')[0] + '|') for l in lines), 'c149 already queued'
hit = [i for i, l in enumerate(lines) if l.startswith('rafiurrahman01/enveda-exp002-p144b-icegl514|')]
lines = [l for i, l in enumerate(lines) if i not in hit]
k = next((i + 1 for i, l in enumerate(lines) if l.startswith('rafiurrahman01/enveda-exp002-c147-icegl514-e1|')), len(lines))
lines.insert(k, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('QUEUE: P144B lines removed', len(hit), '| child-149 v2 at position', k + 1)
EOF
else
  echo "child-149 v2 not READY (or past 23:55 UTC): P144B stays in the queue"
fi
cut -c1-100 $MAIN/reports/submit_queue.txt
