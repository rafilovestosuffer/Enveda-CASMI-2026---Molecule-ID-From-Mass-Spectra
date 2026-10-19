#!/usr/bin/env bash
# child-036 (c027 + engine-1 generator config D): wait for the pre-registered expA102 verdict
# (reports/val/gen_cfg_c027_study_genD.json, written by scripts/after_genD_c027.sh); only if child-027 + D is a candidate,
# commit-smoke on whichever team account has a free GPU slot first, check markers, append the queue line to the END of
# reports/submit_queue.txt. Never submits. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
R=reports/val/gen_cfg_c027_study_genD.json
for i in $(seq 1 120); do [ -s "$R" ] && break; sleep 300; done
V=$(.venv/Scripts/python.exe -c "import json;v=json.load(open('$R'))['verdict'].get('c027r',{});print('candidate' if v.get('candidate') else ('incomplete' if not v.get('complete') else 'no'))" 2>/dev/null)
say "c036: expA102 verdict for child-027 + D: ${V:-missing}"
[ "$V" = candidate ] || exit 0
SLUG=enveda-exp002-c036-c027-gend; ACC=""; v=""
for i in $(seq 1 60); do
  out=$(bash scripts/kg_rhrh.sh kernels push -p tmp/c036_c027_gend_rhrh 2>&1 | tail -2 | tr '\n' ' ')
  case "$out" in *successfully*) ACC=rhrh; v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
  out2=$(kaggle kernels push -p EXP/EXP002/kernels/c036_c027_gend 2>&1 | tail -2 | tr '\n' ' ')
  case "$out2" in *successfully*) ACC=rafi; v=$(echo "$out2" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
  say "c036 push waiting (rhrh: $(echo $out | cut -c1-60) | rafi: $(echo $out2 | cut -c1-60))"
  sleep 600
done
[ -n "$v" ] || { say "c036 push failed"; exit 2; }
OWN=$([ "$ACC" = rhrh ] && echo rhrhrhrhrh || echo rafiurrahman01)
cli() { if [ "$ACC" = rhrh ]; then bash scripts/kg_rhrh.sh "$@"; else kaggle "$@"; fi; }
say "c036 pushed on $ACC v$v"
for i in $(seq 1 120); do
  s=$(cli kernels status "$OWN/$SLUG" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$SLUG FAILED: $s"; exit 3 ;; esac
  sleep 120
done
D=reports/val/$SLUG; mkdir -p "$D"
cli kernels output "$OWN/$SLUG" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$SLUG missing csv/log"; exit 4; }
for m in "E2R2_APPLIED" "v7c FRAG gap molecules"; do
  grep -q -- "$m" "$L" || { say "$SLUG marker '$m' missing"; exit 5; }
done
grep -q "Traceback" "$L" && { say "$SLUG Traceback in log"; exit 6; }
[ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$SLUG rows != 400"; exit 7; }
KEY=$([ "$ACC" = rhrh ] && echo "rhrhrhrhrh/$SLUG" || echo "$SLUG")
SUM=$(.venv/Scripts/python.exe -c "import json;v=json.load(open('$R'))['verdict']['c027r'];print(', '.join(f'{k} {v[k]:+.3f}' for k in ('npx-lib','nospece2_exact','npx-dbdrop','npx-class3')))")
echo "$KEY|$v|$D/submission.csv|exp002 child-036 = c027 + engine-1 generator config D (30 spectral parents; fame-independent recall; 17 Oct genlock probe +0.008); expA102 panels vs c027r: $SUM" > "$D/queue_line.txt"
if grep -qF -- "$SLUG|" "$Q" 2>/dev/null; then say "$SLUG already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued $KEY v$v at the end"; fi
exit 0
