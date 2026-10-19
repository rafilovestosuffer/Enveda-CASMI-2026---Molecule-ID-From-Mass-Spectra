#!/usr/bin/env bash
# Disagreement probes on child-027 (D-2026-10-18-07): smoke on rhrh (two at a time), check PROBE_APPLIED / 400 rows / one
# candidate per row, then append each queue line to reports/submit_queue.txt in the pre-registered order
# (pcdis, pcdisF -> 19 Oct; e2dis, e2disF, final2 -> 20 Oct; the hourly submitter takes 5 per UTC day from the head).
# Never submits itself. If this laptop restarts, rerun by hand (already-queued slugs are skipped).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
cli() { bash scripts/kg_rhrh.sh "$@"; }
declare -A MSG=(
 [pcdis]="exp002 PROBE pcdis-c027: promoted PubChem pre-fusion lead only where it differs from child-027's top-1, CCO elsewhere; count = PubChem right & F wrong (D-2026-10-18-07)"
 [pcdisF]="exp002 PROBE pcdisF-c027: child-027 top-1 only where the promoted PubChem lead differs from it, CCO elsewhere; count = F right & PubChem wrong (D-2026-10-18-07)"
 [e2dis]="exp002 PROBE e2dis-c027: engine-2 top-1 only where it differs from child-027's top-1, CCO elsewhere (D-2026-10-18-07)"
 [e2disF]="exp002 PROBE e2disF-c027: child-027 top-1 only where engine 2's top-1 differs from it, CCO elsewhere (D-2026-10-18-07)"
 [final2]="exp002 PROBE final2-c027: child-027 rank-2 candidate only, CCO when absent; count = truth at rank 2 (D-2026-10-18-07)")
slug() { echo "enveda-exp002-probe-$(echo "$1" | tr 'A-Z' 'a-z')-c027-top1"; }
push() {
  for i in $(seq 1 30); do
    out=$(cli kernels push -p "tmp/probe_${1}_c027_top1_rhrh" 2>&1 | tail -2 | tr '\n' ' ')
    case "$out" in *successfully*) echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1; return 0 ;; esac
    say "probe $1 push waiting: $(echo "$out" | cut -c1-90)"
    sleep 600
  done
  return 1
}
check_queue() {  # $1 head $2 version
  local h=$1 v=$2 S; S=$(slug "$1")
  for i in $(seq 1 150); do
    s=$(cli kernels status "rhrhrhrhrh/$S" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$S FAILED: $s"; return 3 ;; esac
    sleep 120
  done
  D=reports/val/$S; mkdir -p "$D"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 cli kernels output "rhrhrhrhrh/$S" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$S missing csv/log"; return 4; }
  grep -q "PROBE_APPLIED" "$L" || { say "$S PROBE_APPLIED missing"; return 5; }
  grep -q "Traceback" "$L" && { say "$S Traceback in log"; return 6; }
  chk=$(.venv/Scripts/python.exe -c "
import pandas as pd
s = pd.read_csv('$D/submission.csv', dtype=str, keep_default_na=False)
print(len(s), int(s.smiles.str.contains(';').sum()), int((s.smiles == 'CCO').sum()))")
  read -r n semi cco <<< "$chk"
  [ "$n" = 400 ] && [ "$semi" = 0 ] || { say "$S bad csv: rows $n, multi-candidate rows $semi"; return 7; }
  echo "rhrhrhrhrh/$S|$v|$D/submission.csv|${MSG[$h]}" > "$D/queue_line.txt"
  if grep -qF -- "$S|" "$Q" 2>/dev/null; then say "$S already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued $S v$v (visible test: $cco of 400 rows CCO)"; fi
  return 0
}
v1=$(push pcdis) || exit 2; v2=$(push pcdisF) || exit 2
say "probes pushed on rhrh: pcdis v$v1, pcdisF v$v2"
check_queue pcdis "$v1"; check_queue pcdisF "$v2"
v3=$(push e2dis) || exit 2; v4=$(push e2disF) || exit 2
say "probes pushed on rhrh: e2dis v$v3, e2disF v$v4"
check_queue e2dis "$v3"; check_queue e2disF "$v4"
v5=$(push final2) || exit 2
say "probe pushed on rhrh: final2 v$v5"
check_queue final2 "$v5"
exit 0
