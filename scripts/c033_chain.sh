#!/usr/bin/env bash
# child-033 (c027 + E1 scores + expA99 arbiter): after reports/val/arbiter_parity_c027r.json PASS, commit-smoke on
# whichever team account has a free GPU slot first (rhrh copy or Rafi folder), check markers, append the queue line to
# the END of reports/submit_queue.txt. Never submits. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
P=$(.venv/Scripts/python.exe -c "import json;print(json.load(open('reports/val/arbiter_parity_c027r.json'))['parity'])" 2>/dev/null)
[ "$P" = PASS ] || { say "c033: parity $P, not smoked"; exit 1; }
SLUG=enveda-exp002-c033-c027-arbiter; ACC=""; v=""
for i in $(seq 1 60); do
  out=$(bash scripts/kg_rhrh.sh kernels push -p tmp/c033_c027_arbiter_rhrh 2>&1 | tail -2 | tr '\n' ' ')
  case "$out" in *successfully*) ACC=rhrh; v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
  out2=$(kaggle kernels push -p EXP/EXP002/kernels/c033_c027_arbiter 2>&1 | tail -2 | tr '\n' ' ')
  case "$out2" in *successfully*) ACC=rafi; v=$(echo "$out2" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
  say "c033 push waiting (rhrh: $(echo $out | cut -c1-60) | rafi: $(echo $out2 | cut -c1-60))"
  sleep 600
done
[ -n "$v" ] || { say "c033 push failed"; exit 2; }
OWN=$([ "$ACC" = rhrh ] && echo rhrhrhrhrh || echo rafiurrahman01)
cli() { if [ "$ACC" = rhrh ]; then bash scripts/kg_rhrh.sh "$@"; else kaggle "$@"; fi; }
say "c033 pushed on $ACC v$v"
for i in $(seq 1 120); do
  s=$(cli kernels status "$OWN/$SLUG" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$SLUG FAILED: $s"; exit 3 ;; esac
  sleep 120
done
D=reports/val/$SLUG; mkdir -p "$D"
cli kernels output "$OWN/$SLUG" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$SLUG missing csv/log"; exit 4; }
for m in "ARB_APPLIED" "E2R2_APPLIED" "v7c FRAG gap molecules" "child-028 E1 molecules scored"; do
  grep -q -- "$m" "$L" || { say "$SLUG marker '$m' missing"; exit 5; }
done
grep -q "ARB_FAILED\|Traceback" "$L" && { say "$SLUG ARB_FAILED/Traceback in log"; exit 6; }
[ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$SLUG rows != 400"; exit 7; }
KEY=$([ "$ACC" = rhrh ] && echo "rhrhrhrhrh/$SLUG" || echo "$SLUG")
echo "$KEY|$v|$D/submission.csv|exp002 child-033 = c027 + E1 scores (features only) + expA99 class-aware rank-1 arbiter (DELTA 0.10); panels vs c027r: lib +0.001, nospece2 +0.015, dbdrop +0.203, class-3 +0.100 (same 250 NPX molecules: calibration)" > "$D/queue_line.txt"
if grep -qF -- "$SLUG|" "$Q" 2>/dev/null; then say "$SLUG already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued $KEY v$v at the end"; fi
exit 0
