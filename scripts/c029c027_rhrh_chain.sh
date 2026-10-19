#!/usr/bin/env bash
# rhrh COPY (the Rafi push sat in the Kaggle GPU queue > 1 h) of child-029 on the c027 parent (c027 + engine-1 generated top-1 at final rank 2; expA76 rule PASS on the c027 base;
# 17 Oct genlock probe +0.008 -> rank-2 tier of D-2026-10-16-05): commit-smoke on Rafi, check markers, append the queue
# line to the END of reports/submit_queue.txt. Never submits. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
SLUG=enveda-exp002-c029-c027-genr2; DIR=tmp/c029_c027_genr2_rhrh; v=""
for i in $(seq 1 60); do
  out=$(bash scripts/kg_rhrh.sh kernels push -p "$DIR" 2>&1 | tail -2 | tr '\n' ' ')
  case "$out" in *successfully*) v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
  say "c029c027 push waiting: $(echo $out | cut -c1-80)"
  sleep 600
done
[ -n "$v" ] || { say "$SLUG push failed"; exit 2; }
say "$SLUG (rhrh copy) pushed on rhrh v$v"
for i in $(seq 1 120); do
  s=$(bash scripts/kg_rhrh.sh kernels status "rhrhrhrhrh/$SLUG" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$SLUG FAILED: $s"; exit 3 ;; esac
  sleep 120
done
D=reports/val/$SLUG-rhrh; mkdir -p "$D"
bash scripts/kg_rhrh.sh kernels output "rhrhrhrhrh/$SLUG" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$SLUG missing csv/log"; exit 4; }
for m in "GEN_APPLIED" "generated base top-1 molecules" "E2R2_APPLIED" "v7c FRAG gap molecules"; do
  grep -q -- "$m" "$L" || { say "$SLUG marker '$m' missing"; exit 5; }
done
grep -q "GEN_FAILED\|Traceback" "$L" && { say "$SLUG GEN_FAILED/Traceback in log"; exit 6; }
[ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$SLUG rows != 400"; exit 7; }
echo "rhrhrhrhrh/$SLUG|$v|$D/submission.csv|exp002 child-029 on c027 = c027 + engine-1 generated top-1 at final rank 2 (expA76 rule PASS on the c027 base: NPX lib 0, f0 lib -0.0007, dbdrop +0.011, class-3 +0.023); 17 Oct genlock probe +0.008 -> rank-2 tier" > "$D/queue_line.txt"
if grep -qF -- "$SLUG|" "$Q" 2>/dev/null; then say "$SLUG already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued rhrhrhrhrh/$SLUG v$v at the end (rhrh copy)"; fi
exit 0
