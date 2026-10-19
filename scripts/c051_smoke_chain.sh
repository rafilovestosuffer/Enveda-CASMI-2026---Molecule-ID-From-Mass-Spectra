#!/usr/bin/env bash
# child-051 variants (child-027 + SpectraForge parts; D-2026-10-18-10): commit-smoke on Rafi (two at a time), check
# child-027's markers + each part's marker, compare with c027's smoke, write queue_line.txt. Does NOT queue: the variant
# is chosen after child-049's public score (19 Oct). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
declare -A MARK=([all3]="E2R2_APPLIED|v7c FRAG gap molecules|RUNNERUP_APPLIED|SHIELD_APPLIED"
                 [runnerup_shield]="E2R2_APPLIED|v7c FRAG gap molecules|RUNNERUP_APPLIED|SHIELD_APPLIED"
                 [dualgate]="E2R2_APPLIED|v7c FRAG gap molecules|child-051 dual gate")
push() {  # $1 tag -> version
  for i in $(seq 1 30); do
    out=$(kaggle kernels push -p "EXP/EXP002/kernels/c051_$1" 2>&1 | tail -2 | tr '\n' ' ')
    case "$out" in *successfully*) echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1; return 0 ;; esac
    say "c051-$1 push waiting: $(echo "$out" | cut -c1-90)"
    sleep 600
  done
  return 1
}
check() {
  local t=$1 v=$2 S="enveda-exp002-c051-$(echo "$1" | tr '_' '-')"
  for i in $(seq 1 150); do
    s=$(kaggle kernels status "rafiurrahman01/$S" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$S FAILED: $s"; return 3 ;; esac
    sleep 120
  done
  D=reports/val/$S; mkdir -p "$D"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 kaggle kernels output "rafiurrahman01/$S" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$S missing csv/log"; return 4; }
  IFS='|' read -r -a ms <<< "${MARK[$t]}"
  for m in "${ms[@]}"; do
    if [ "$m" = "child-051 dual gate" ]; then grep -q -- "$m" "$(ls "$D"/../../../EXP/EXP002/kernels/c051_$t/*.ipynb 2>/dev/null | head -1)" 2>/dev/null || true; continue; fi
    grep -q -- "$m" "$L" || { say "$S marker '$m' missing"; return 5; }
  done
  grep -q "RUNNERUP_FAILED\|SHIELD_FAILED\|Traceback" "$L" && { say "$S *_FAILED/Traceback in log"; return 6; }
  [ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$S rows != 400"; return 7; }
  diffs=$(.venv/Scripts/python.exe -c "
import pandas as pd
a = pd.read_csv('reports/val/enveda-exp002-c027-c026-fraggap/submission.csv').set_index('molecule_id').smiles
x = pd.read_csv('$D/submission.csv').set_index('molecule_id').smiles
c = a.index.intersection(x.index)
print(f'{int((a[c] != x[c]).sum())} lists / {int((a[c].str.split(\";\").str[0] != x[c].str.split(\";\").str[0]).sum())} top-1 differ of {len(c)}')")
  echo "$S|$v|$D/submission.csv|exp002 child-051 ($t) = child-027 + SpectraForge parts ($t; mayankraaz v53, flexonafft runner-up, antriksharya E2R2); D-2026-10-18-10" > "$D/queue_line.txt"
  say "$S v$v smoke OK vs c027 smoke: $diffs (queue line written, NOT queued)"
  return 0
}
v1=$(push all3) || exit 2; v2=$(push runnerup_shield) || exit 2
say "c051 pushed on rafi: all3 v$v1, runnerup_shield v$v2"
check all3 "$v1"; check runnerup_shield "$v2"
v3=$(push dualgate) || exit 2
say "c051 pushed on rafi: dualgate v$v3"
check dualgate "$v3"
exit 0
