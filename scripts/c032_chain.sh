#!/usr/bin/env bash
# child-032 (c028 + expA96 arbiter) and its one-candidate probe twin: only after reports/val/arbiter_parity.json says
# PASS, commit-smoke both on rhrhrhrhrh (retry until a GPU slot frees), check log markers, save the queue lines and
# append them to the END of reports/submit_queue.txt (hourly submitter, submit_gate.py, <= 5/day). Never submits.
# D-2026-10-17-02. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 120); do [ -s reports/val/arbiter_parity.json ] && break; sleep 120; done
P=$(.venv/Scripts/python.exe -c "import json;print(json.load(open('reports/val/arbiter_parity.json'))['parity'])" 2>/dev/null)
say "c032: arbiter parity $P"
[ "$P" = PASS ] || exit 1
smoke() {   # dir slug message probe(0/1)
  local dir=$1 slug=$2 msg=$3 probe=$4 out v="" s
  for i in $(seq 1 48); do
    out=$(bash scripts/kg_rhrh.sh kernels push -p "$dir" 2>&1 | tail -2 | tr '\n' ' ')
    say "push $dir: $out"
    case "$out" in *successfully*) v=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); break ;; esac
    sleep 600
  done
  [ -n "$v" ] || { say "$slug push failed"; return 2; }
  for i in $(seq 1 120); do
    s=$(bash scripts/kg_rhrh.sh kernels status "rhrhrhrhrh/$slug" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$slug FAILED: $s"; return 3 ;; esac
    sleep 120
  done
  local D=reports/val/$slug; mkdir -p "$D"
  bash scripts/kg_rhrh.sh kernels output "rhrhrhrhrh/$slug" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  local L; L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$slug missing csv/log"; return 4; }
  for m in "ARB_APPLIED" "E2R2_APPLIED" "v7c FRAG gap molecules" "child-028 E1 molecules scored"; do
    grep -q -- "$m" "$L" || { say "$slug marker '$m' missing"; return 5; }
  done
  grep -q "ARB_FAILED" "$L" && { say "$slug ARB_FAILED in log"; return 5; }
  grep -q "Traceback" "$L" && { say "$slug log has a Traceback"; return 6; }
  [ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$slug rows != 400"; return 8; }
  if [ "$probe" = 1 ]; then
    grep -q "PROBE_APPLIED" "$L" || { say "$slug PROBE_APPLIED missing"; return 5; }
    multi=$(.venv/Scripts/python.exe -c "import pandas as pd;d=pd.read_csv('$D/submission.csv',dtype=str);print(int(d.smiles.str.contains(';').sum()))")
    [ "$multi" -eq 0 ] || { say "$slug has $multi multi-candidate rows"; return 9; }
  fi
  echo "rhrhrhrhrh/$slug|$v|$D/submission.csv|$msg" > "$D/queue_line.txt"
  if grep -qF -- "rhrhrhrhrh/$slug|" "$Q" 2>/dev/null; then say "$slug already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued rhrhrhrhrh/$slug v$v at the end"; fi
}
smoke tmp/probe_arbiter_top1_rhrh enveda-exp002-probe-arbiter-top1 \
  "exp002 PROBE arbiter: expA96 class-aware arbiter rank-1 choice on child-028, one candidate per molecule; compare with probe_final; NOT a final pick" 1
smoke tmp/c032_c028_arbiter_rhrh enveda-exp002-c032-c028-arbiter \
  "exp002 child-032 = c028 + expA96 class-aware rank-1 arbiter (DELTA 0.10); panels vs c029: lib -0.002, nospece2 +0.028, dbdrop +0.170, class-3 +0.070 (same 250 NPX molecules: calibration)" 0
exit 0
