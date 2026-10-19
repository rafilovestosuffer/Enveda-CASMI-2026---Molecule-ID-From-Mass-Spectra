#!/usr/bin/env bash
# child-029 / child-030 (expA76) after the 17 Oct GPU reset, on rafiurrahman01 (its second GPU slot; nospece2 holds the
# first): commit smoke c029, then c030; check log markers; save each queue line; wait for the c028 gate
# (after_nospece2.sh) and run the pre-registered EXP/EXP002/harness/c029_gate.py; append passing lines to the END of
# reports/submit_queue.txt (so they follow c027/c028; the hourly submitter sends them on a later UTC day).
# Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
target=$(date -u -d 2026-10-17T00:03:00Z +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 60; done
smoke() {   # $1 dir, $2 slug, $3 message -> writes reports/val/<slug>/queue_line.txt on success
  local dir=$1 slug=$2 msg=$3 out v="" s
  for i in $(seq 1 24); do
    out=$(kaggle kernels push -p "$dir" 2>&1 | tail -2 | tr '\n' ' ')
    say "push $dir: $out"
    case "$out" in *successfully*) v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
    sleep 600
  done
  [ -n "$v" ] || { say "$slug push failed"; return 2; }
  for i in $(seq 1 120); do
    s=$(kaggle kernels status "rafiurrahman01/$slug" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$slug FAILED: $s"; return 3 ;; esac
    sleep 120
  done
  local D=reports/val/$slug; mkdir -p "$D"
  kaggle kernels output "rafiurrahman01/$slug" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$|e2r2_stats[.]json$)' -o >/dev/null 2>&1
  local L; L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$slug missing csv/log"; return 4; }
  for m in "GEN_APPLIED" "E2R2_APPLIED" "v7c FRAG gap molecules" "child-028 E1 molecules scored"; do
    grep -q -- "$m" "$L" || { say "$slug marker '$m' missing"; return 5; }
  done
  grep -q "Traceback" "$L" && { say "$slug log has a Traceback"; return 6; }
  local e1; e1=$(grep -o -E "child-028 E1 molecules scored [0-9]+" "$L" | grep -o -E '[0-9]+$' | head -1)
  [ -n "$e1" ] && [ "$e1" -ge 10 ] || { say "$slug E1 scored ${e1:-none} < 10"; return 7; }
  [ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$slug rows != 400"; return 8; }
  echo "$slug|$v|$D/submission.csv|$msg" > "$D/queue_line.txt"
  say "$slug v$v smoke checks PASS (E1 scored $e1); queue line saved, NOT queued yet"
}
smoke EXP/EXP002/kernels/c029_c028_genr2 enveda-exp002-c029-c028-genr2 \
  "exp002 child-029 = c028 + engine-1 generated top-1 inserted at final rank 2 (class-3 route); expA76 class-3 sim +0.024, NPX dbdrop +0.010, class-1 panels >= -0.0007; nospece2 gate passed"
smoke EXP/EXP002/kernels/c030_c028_genlock enveda-exp002-c030-c028-genlock \
  "exp002 child-030 = c028 + engine-1 generated top-1 locked at final rank 1; CALIBRATION PROBE of the hidden class-3/PubChem-only share (expA76 class-3 sim +0.094, NPX dbdrop +0.042, fold0_np lib -0.013: not a candidate)"
for i in $(seq 1 200); do [ -s reports/val/c028_gate.json ] && break; sleep 300; done
[ -s reports/val/c028_gate.json ] || { say "c028 gate never ran: c029/c030 NOT queued"; exit 9; }
r=$(.venv/Scripts/python.exe EXP/EXP002/harness/c029_gate.py 2>&1 | grep "C029 GATE" | tail -1)
say "$r"
for pair in "C029 GATE PASS|enveda-exp002-c029-c028-genr2" "C030 GATE PASS|enveda-exp002-c030-c028-genlock"; do
  tag=${pair%%|*}; slug=${pair##*|}; f=reports/val/$slug/queue_line.txt
  case "$r" in *"$tag"*)
    if [ -s "$f" ]; then
      if grep -qF -- "$(cut -d'|' -f4 "$f")" "$Q" 2>/dev/null; then say "$slug already queued"; else cat "$f" >> "$Q"; say "queued $slug at the end"; fi
    else say "$slug passed the gate but has no checked smoke: NOT queued"; fi ;;
  *) say "$slug NOT queued (gate)";;
  esac
done
exit 0
