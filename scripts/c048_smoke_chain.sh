#!/usr/bin/env bash
# child-048 (base + expA117 H3; D-2026-10-18-04): commit-smoke the c040 and c042 variants on rhrh's GPU, each only after
# its parity file says PASS; check the base's markers + GEN3_APPLIED, compare with the base's own smoke, write
# queue_line.txt. It does NOT append to reports/submit_queue.txt (the variant is chosen after the 18 Oct reading).
# Never submits. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
cli() { bash scripts/kg_rhrh.sh "$@"; }
declare -A PAR=([c040]=reports/val/arbiter_parity_c027r_noc_genr2_gen3.json [c042]=reports/val/arbiter_parity_c027r_genD_noc_genr2_gen3.json)
declare -A BASEDIR=([c040]=enveda-exp002-c040-c027-arbnoc-genr2 [c042]=enveda-exp002-c042-c040-gend)
MARKS="switch_filter|GEN_APPLIED|ARB_APPLIED|E2R2_APPLIED|v7c FRAG gap molecules|child-028 E1 molecules scored|GEN3_APPLIED"
parity_ok() {  # $1 base: wait up to 60 min for the parity file
  for i in $(seq 1 60); do
    [ -s "${PAR[$1]}" ] && break
    sleep 60
  done
  [ "$(.venv/Scripts/python.exe -c "import json;print(json.load(open('${PAR[$1]}'))['parity'])" 2>/dev/null)" = PASS ]
}
push() {
  for i in $(seq 1 30); do
    out=$(cli kernels push -p "tmp/c048_${1}_gen3_rhrh" 2>&1 | tail -2 | tr '\n' ' ')
    case "$out" in *successfully*) echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1; return 0 ;; esac
    say "c048-$1 push waiting: $(echo "$out" | cut -c1-90)"
    sleep 600
  done
  return 1
}
check() {
  local b=$1 v=$2 SLUG=enveda-exp002-c048-$1-gen3
  for i in $(seq 1 150); do
    s=$(cli kernels status "rhrhrhrhrh/$SLUG" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$SLUG FAILED: $s"; return 3 ;; esac
    sleep 120
  done
  D=reports/val/$SLUG; mkdir -p "$D"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 cli kernels output "rhrhrhrhrh/$SLUG" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$SLUG missing csv/log"; return 4; }
  IFS='|' read -r -a ms <<< "$MARKS"
  for m in "${ms[@]}"; do grep -q -- "$m" "$L" || { say "$SLUG marker '$m' missing"; return 5; }; done
  grep -q "ARB_FAILED\|GEN_FAILED\|GEN3_FAILED\|Traceback" "$L" && { say "$SLUG *_FAILED/Traceback in log"; return 6; }
  [ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$SLUG rows != 400"; return 7; }
  g3=$(grep -o 'GEN3_APPLIED {[^}]*}' "$L" | head -1)
  diffs=$(.venv/Scripts/python.exe -c "
import pandas as pd
a = pd.read_csv('reports/val/${BASEDIR[$b]}/submission.csv').set_index('molecule_id').smiles
x = pd.read_csv('$D/submission.csv').set_index('molecule_id').smiles
c = a.index.intersection(x.index)
print(f'{int((a[c] != x[c]).sum())} lists / {int((a[c].str.split(\";\").str[0] != x[c].str.split(\";\").str[0]).sum())} top-1 differ of {len(c)}')")
  echo "rhrhrhrhrh/$SLUG|$v|$D/submission.csv|exp002 child-048 = child-${b#c} + expA117 H3 (engine-1 first generated candidate at rank 3 when the final top-1 is not generated); panels on child-042: class-3 +0.015, dbdrop +0.009, lib -0.001, nospece2 -0.002; D-2026-10-18-04" > "$D/queue_line.txt"
  say "$SLUG v$v smoke OK: $g3 | vs base smoke: $diffs (queue line written, NOT queued)"
  return 0
}
parity_ok c040 || { say "c048-c040 parity not PASS, not smoked"; exit 1; }
v40=$(push c040) || { say "c048-c040 push failed"; exit 2; }
say "c048-c040 pushed on rhrh v$v40"
if parity_ok c042; then
  v42=$(push c042) || { say "c048-c042 push failed"; exit 2; }
  say "c048-c042 pushed on rhrh v$v42"
else
  say "c048-c042 parity not PASS, not smoked"; v42=""
fi
check c040 "$v40"
[ -n "$v42" ] && check c042 "$v42"
exit 0
