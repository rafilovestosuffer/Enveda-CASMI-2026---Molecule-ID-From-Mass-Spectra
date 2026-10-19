#!/usr/bin/env bash
# Source-sublist probes (D-2026-10-18-08): smoke on rhrh (two at a time), check PROBE_APPLIED / 400 rows / one
# candidate per row, then append each queue line to reports/submit_queue.txt in the pre-registered order
# (gensub-c027, gensub-c036 -> 20 Oct after e2dis / e2disF / final2; pcsub, poolsub, e2sub -> 21 Oct).
# Never submits itself. If this laptop restarts, rerun by hand (already-queued slugs are skipped).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
cli() { bash scripts/kg_rhrh.sh "$@"; }
declare -A MSG=(
 [gensub_c027]="exp002 PROBE gensub-c027: engine-1 generated base candidates only (up to 25, base order), CCO elsewhere; MRR = generated mass (D-2026-10-18-08)"
 [gensub_c036]="exp002 PROBE gensub-c036: engine-1 generated base candidates under config D only (up to 25), CCO elsewhere (D-2026-10-18-08)"
 [pcsub_c027]="exp002 PROBE pcsub-c027: PubChem-channel candidates not in engine 1's base list only (up to 25), CCO elsewhere (D-2026-10-18-08)"
 [poolsub_c027]="exp002 PROBE poolsub-c027: engine-1 non-generated base candidates only (up to 25), CCO elsewhere (D-2026-10-18-08)"
 [e2sub_c027]="exp002 PROBE e2sub-c027: engine-2 list only (up to 25), CCO elsewhere (D-2026-10-18-08)")
slug() { echo "enveda-exp002-probe-$(echo "$1" | tr '_' '-')-top1"; }
push() {
  for i in $(seq 1 30); do
    out=$(cli kernels push -p "tmp/probe_${1}_top1_rhrh" 2>&1 | tail -2 | tr '\n' ' ')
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
print(len(s), int((s.smiles.str.split(';').map(len) > 25).sum()), int((s.smiles == 'CCO').sum()))")
  read -r n semi cco <<< "$chk"
  [ "$n" = 400 ] && [ "$semi" = 0 ] || { say "$S bad csv: rows $n, lists over 25: $semi"; return 7; }
  echo "rhrhrhrhrh/$S|$v|$D/submission.csv|${MSG[$h]}" > "$D/queue_line.txt"
  if grep -qF -- "$S|" "$Q" 2>/dev/null; then say "$S already queued"; else cat "$D/queue_line.txt" >> "$Q"; say "queued $S v$v (visible test: $cco of 400 rows CCO)"; fi
  return 0
}
v1=$(push gensub_c027) || exit 2; v2=$(push gensub_c036) || exit 2
say "probes pushed on rhrh: gensub-c027 v$v1, gensub-c036 v$v2"
check_queue gensub_c027 "$v1"; check_queue gensub_c036 "$v2"
v3=$(push pcsub_c027) || exit 2; v4=$(push poolsub_c027) || exit 2
say "probes pushed on rhrh: pcsub v$v3, poolsub v$v4"
check_queue pcsub_c027 "$v3"; check_queue poolsub_c027 "$v4"
v5=$(push e2sub_c027) || exit 2
say "probe pushed on rhrh: e2sub v$v5"
check_queue e2sub_c027 "$v5"
exit 0
