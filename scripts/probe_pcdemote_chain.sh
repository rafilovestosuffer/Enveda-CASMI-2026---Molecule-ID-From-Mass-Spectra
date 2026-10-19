#!/usr/bin/env bash
# PROBE pcdemote-c027 (17 Oct; D-2026-10-17-09): c027 top-1 with PubChem-only top-1s demoted to the first pool /
# generated candidate; commit-smoke on Rafi, check markers, append the queue line to the END of
# reports/submit_queue.txt. Never a final pick. Never submits. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
SLUG=enveda-exp002-probe-pcdemote-c027-top1; DIR=EXP/EXP002/kernels/probe_pcdemote_c027_top1; v=""
for i in $(seq 1 60); do
  out=$(kaggle kernels push -p "$DIR" 2>&1 | tail -2 | tr '\n' ' ')
  case "$out" in *successfully*) v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
  say "probe-pcdemote-c027 push waiting: $(echo $out | cut -c1-80)"
  sleep 600
done
[ -n "$v" ] || { say "$SLUG push failed"; exit 2; }
say "$SLUG pushed on rafi v$v"
for i in $(seq 1 120); do
  s=$(kaggle kernels status "rafiurrahman01/$SLUG" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$SLUG FAILED: $s"; exit 3 ;; esac
  sleep 120
done
D=reports/val/$SLUG; mkdir -p "$D"
kaggle kernels output "rafiurrahman01/$SLUG" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$SLUG missing csv/log"; exit 4; }
for m in "PROBE_APPLIED" "E2R2_APPLIED" "v7c FRAG gap molecules"; do
  grep -q -- "$m" "$L" || { say "$SLUG marker '$m' missing"; exit 5; }
done
grep -q "Traceback" "$L" && { say "$SLUG Traceback in log"; exit 6; }
[ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$SLUG rows != 400"; exit 7; }
echo "$SLUG|$v|$D/submission.csv|exp002 PROBE pcdemote-c027: child-027 top-1, but a PubChem-only top-1 is replaced by the first pool/generated candidate; one candidate; compare with probe final-c027; NOT a final pick" > "$D/queue_line.txt"
if grep -qF -- "$SLUG|" "$Q" 2>/dev/null; then say "$SLUG already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued $SLUG v$v at the end"; fi
exit 0
