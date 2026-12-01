#!/usr/bin/env bash
# D-2026-12-01-16: push child-149 / child-150 (E1 weight 3.0) when the child-147 / child-148 v2 commits have freed account 1's
# GPU slots, wait for their commits and run the commit gates (E1 line, [icegl2] line, genchild_check vs P144B, submit_gate).
# Does NOT queue: the 3 Dec queue needs D147 >= +0.000 first (D-2026-12-01-15). Writes reports/val/<tag>/READY on pass.
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
st() { timeout 120 kaggle kernels status "rafiurrahman01/$1" 2>&1 | tail -1; }
fin() { case "$1" in *COMPLETE*|*ERROR*|*CANCEL*) return 0 ;; *) return 1 ;; esac; }
declare -A PUSHED
for i in $(seq 1 80); do        # up to 4 h for the slots
  s147=$(st enveda-exp002-c147-icegl514-e1); s148=$(st enveda-exp002-c148-icegl514-e1-ownq)
  free=0; fin "$s147" && free=$((free+1)); fin "$s148" && free=$((free+1))
  for pair in c149:enveda-exp002-c149-icegl514-e1w3 c150:enveda-exp002-c150-icegl514-e1w3-ownq; do
    tag=${pair%%:*}; slug=${pair#*:}
    [ -n "${PUSHED[$tag]:-}" ] && continue
    [ "$free" -ge 1 ] || continue
    r=$(cd EXP/EXP002/kernels && timeout 600 kaggle kernels push -p "$slug" 2>&1 | grep -v Warning | tail -1)
    echo "$(date -u +%FT%TZ) push $tag: $r"; echo "$(date -u +%FT%TZ) $tag: pushed ($r)" >> $MAIN/reports/post_reset_push.log
    case "$r" in *successfully*) PUSHED[$tag]=1; free=$((free-1)) ;; esac
  done
  [ -n "${PUSHED[c149]:-}" ] && [ -n "${PUSHED[c150]:-}" ] && break
  sleep 180
done
declare -A DONE
for i in $(seq 1 80); do
  for pair in c149:enveda-exp002-c149-icegl514-e1w3 c150:enveda-exp002-c150-icegl514-e1w3-ownq; do
    tag=${pair%%:*}; slug=${pair#*:}
    [ -n "${DONE[$tag]:-}" ] && continue
    [ -n "${PUSHED[$tag]:-}" ] || { DONE[$tag]="not pushed"; continue; }
    s=$(st "$slug")
    if fin "$s"; then
      DONE[$tag]="$s"; echo "$(date -u +%FT%TZ) $tag: $s"
      D=reports/val/$tag; mkdir -p "$D"
      for try in 1 2 3; do
        timeout 600 kaggle kernels output "rafiurrahman01/$slug" -p "$D" \
          --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
        [ -s "$D/submission.csv" ] && break
        sleep 60
      done
    fi
  done
  [ -n "${DONE[c149]:-}" ] && [ -n "${DONE[c150]:-}" ] && break
  sleep 180
done
for pair in c149:enveda-exp002-c149-icegl514-e1w3 c150:enveda-exp002-c150-icegl514-e1w3-ownq; do
  tag=${pair%%:*}; slug=${pair#*:}; D=reports/val/$tag; ok=1
  echo "=== $tag ${DONE[$tag]:-not finished}"
  case "${DONE[$tag]:-}" in *COMPLETE*) ;; *) ok=0 ;; esac
  e=$(grep -a -h -oE "E1 finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$e"
  [ -n "$e" ] || { echo "no E1 status line"; ok=0; }
  grep -a -h -oE "\[icegl2\][^\\\"]{0,600}" $D/*.log 2>/dev/null | sort -u | cut -c1-200
  r=$($PY scripts/genchild_check.py "$D" reports/val/p144b "$tag" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
  echo "$r" | cut -c1-300; case "$r" in OK*) ;; *) ok=0 ;; esac
  msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
  g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
  [ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
  if [ "$ok" = 1 ]; then
    echo "rafiurrahman01/$slug|1|$WT/$D/submission.csv|$msg" > "$D/READY"; echo "READY $tag (not queued; needs D147 >= 0)"
  else
    echo "NOT READY $tag"
  fi
done
