#!/usr/bin/env bash
# child-031 = child-029 + the generator config chosen by harness/gen_select.py, only if the pre-registered expA90 replay
# (harness/gen_cfg_study.py, run by scripts/gen_npx_chain.sh) reports child-029 + X as a candidate:
# build (children/child-031/build.py X), commit smoke on rafiurrahman01, check log markers, save the queue line and
# append it to the END of reports/submit_queue.txt (the hourly submitter runs submit_gate.py and keeps 2/day).
# Never submits. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 400); do
  TAG=$(.venv/Scripts/python.exe -c "import json;print(json.load(open('reports/val/gen_select.json'))['gpu_tag'])" 2>/dev/null)
  [ -n "$TAG" ] && [ -s "reports/val/gen_cfg_study_$TAG.json" ] && [ "$(date -u +%s)" -gt "$(date -u -d 2026-10-17T00:30:00Z +%s)" ] && break
  sleep 300
done
[ -s "reports/val/gen_cfg_study_$TAG.json" ] || { say "c031: no expA90 result for ${TAG:-?}; not built"; exit 1; }
V=$(.venv/Scripts/python.exe -c "import json;v=json.load(open('reports/val/gen_cfg_study_$TAG.json'))['verdict'].get('c029',{});print('candidate' if v.get('candidate') else ('incomplete' if not v.get('complete') else 'no'))")
say "c031: expA90 verdict for child-029 + $TAG: $V"
[ "$V" = candidate ] || exit 0
X=${TAG#gen}
.venv/Scripts/python.exe EXP/EXP002/children/child-031/build.py "$X" | tee -a "$LOG" || exit 2
DIR=EXP/EXP002/kernels/c031_c029_gen$X; SLUG=enveda-exp002-c031-c029-gen$(echo "$X" | tr "A-Z" "a-z"); v=""
for i in $(seq 1 24); do
  out=$(kaggle kernels push -p "$DIR" 2>&1 | tail -2 | tr '\n' ' ')
  say "push $DIR: $out"
  case "$out" in *successfully*) v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
  sleep 600
done
[ -n "$v" ] || { say "$SLUG push failed"; exit 3; }
for i in $(seq 1 120); do
  s=$(kaggle kernels status "rafiurrahman01/$SLUG" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$SLUG FAILED: $s"; exit 4 ;; esac
  sleep 120
done
D=reports/val/$SLUG; mkdir -p "$D"
kaggle kernels output "rafiurrahman01/$SLUG" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$|e2r2_stats[.]json$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$SLUG missing csv/log"; exit 5; }
M="GEN_APPLIED;E2R2_APPLIED;v7c FRAG gap molecules;child-028 E1 molecules scored"
case "$X" in F|G) M="$M;fingerprint parents" ;; esac
IFS=';' read -ra MS <<< "$M"
for m in "${MS[@]}"; do grep -q -- "$m" "$L" || { say "$SLUG marker '$m' missing"; exit 6; }; done
grep -q "Traceback" "$L" && { say "$SLUG log has a Traceback"; exit 7; }
e1=$(grep -o -E "child-028 E1 molecules scored [0-9]+" "$L" | grep -o -E '[0-9]+$' | head -1)
[ -n "$e1" ] && [ "$e1" -ge 10 ] || { say "$SLUG E1 scored ${e1:-none} < 10"; exit 8; }
[ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$SLUG rows != 400"; exit 9; }
MSG="exp002 child-031 = child-029 + engine-1 generator config $X (more generator parents; expA84/86/89 base-list recall, expA90 full-pipeline replay candidate)"
echo "$SLUG|$v|$D/submission.csv|$MSG" > "$D/queue_line.txt"
if grep -qF -- "$SLUG|" "$Q" 2>/dev/null; then say "$SLUG already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued $SLUG v$v at the end (smoke checks PASS, E1 scored $e1)"; fi
exit 0
