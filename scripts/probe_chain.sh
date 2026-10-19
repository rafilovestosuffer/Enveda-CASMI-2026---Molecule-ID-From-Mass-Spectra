#!/usr/bin/env bash
# Rafi-approved probes (16 Oct): final, genlock, pclock, e2swap — one candidate per molecule, NEVER final picks.
# After the 17 Oct reset: wait until child-030's commit smoke is finished (Rafi's second GPU slot), then commit-smoke the
# four probe kernels one after another, check them, and once reports/val/c028_gate.json exists insert their queue lines
# right after the child-028 line (or at the front when it is not queued), in the order final, genlock, pclock, e2swap.
# daily_submit.sh then sends them at <= 2/day after submit_gate.py. Never submits itself.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
target=$(date -u -d 2026-10-17T00:10:00Z +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 60; done
for i in $(seq 1 120); do   # child-030 smoke done (or failed) -> the second slot is free
  s=$(kaggle kernels status rafiurrahman01/enveda-exp002-c030-c028-genlock 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "probe chain: starting (c030 status: $(echo $s | tr -d '\n' | cut -c1-80))"
declare -A MSG=(
  [final]="exp002 PROBE final: child-028 final top-1 only, one candidate per molecule; NOT a final pick (Rafi-approved 16 Oct)"
  [genlock]="exp002 PROBE genlock: engine-1 generated pre-fusion top-1 at rank 1 else child-028 final top-1, one candidate; NOT a final pick (Rafi-approved 16 Oct)"
  [pclock]="exp002 PROBE pclock: promoted PubChem pre-fusion top-1 at rank 1 else child-028 final top-1, one candidate; NOT a final pick (Rafi-approved 16 Oct)"
  [e2swap]="exp002 PROBE e2swap: engine-2 top-1 at rank 1 else child-028 final top-1, one candidate; NOT a final pick (Rafi-approved 16 Oct)"
)
for h in final genlock pclock e2swap; do
  slug=enveda-exp002-probe-$h-top1; dir=EXP/EXP002/kernels/probe_${h}_top1; v=""
  for i in $(seq 1 18); do
    out=$(kaggle kernels push -p "$dir" 2>&1 | tail -2 | tr '\n' ' ')
    say "push $dir: $out"
    case "$out" in *successfully*) v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
    sleep 600
  done
  [ -n "$v" ] || { say "$slug push failed"; continue; }
  ok=""
  for i in $(seq 1 120); do
    s=$(kaggle kernels status "rafiurrahman01/$slug" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) ok=1; break ;; *ERROR*|*CANCEL*) say "$slug FAILED: $s"; break ;; esac
    sleep 120
  done
  [ -n "$ok" ] || continue
  D=reports/val/$slug; mkdir -p "$D"
  kaggle kernels output "rafiurrahman01/$slug" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$slug missing csv/log"; continue; }
  grep -q "PROBE_APPLIED" "$L" || { say "$slug PROBE_APPLIED missing"; continue; }
  grep -q "Traceback" "$L" && { say "$slug log has a Traceback"; continue; }
  rows=$(($(wc -l < "$D/submission.csv") - 1)); multi=$(tail -n +2 "$D/submission.csv" | grep -c ';')
  [ "$rows" -eq 400 ] && [ "$multi" -eq 0 ] || { say "$slug rows $rows / multi-candidate rows $multi: NOT queued"; continue; }
  echo "$slug|$v|$D/submission.csv|${MSG[$h]}" > "$D/queue_line.txt"
  say "$slug v$v probe smoke PASS; line saved"
done
for i in $(seq 1 200); do [ -s reports/val/c028_gate.json ] && break; sleep 300; done
lines=""
for h in final genlock pclock e2swap; do
  f=reports/val/enveda-exp002-probe-$h-top1/queue_line.txt
  [ -s "$f" ] || continue
  grep -qF -- "$(cut -d'|' -f4 "$f")" "$Q" 2>/dev/null && continue
  lines="$lines$(cat "$f")"$'\n'
done
[ -n "$lines" ] || { say "no probe lines to queue"; exit 0; }
printf '%s' "$lines" > "$Q.ins"
if grep -q "^enveda-exp002-c028-c027-e1alllock|\|^rhrhrhrhrh/enveda-exp002-c028-c027-e1alllock|" "$Q" 2>/dev/null; then
  awk -v f="$Q.ins" '{print} /enveda-exp002-c028-c027-e1alllock\|/ {while ((getline l < f) > 0) print l}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  say "queued $(grep -c . "$Q.ins") probe lines right after child-028"
else
  { cat "$Q.ins"; cat "$Q" 2>/dev/null; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
  say "queued $(grep -c . "$Q.ins") probe lines at the front (child-028 not in the queue)"
fi
rm -f "$Q.ins"
exit 0
