#!/usr/bin/env bash
# child-047 (base + public v51 engine-2 ranker recipe; D-2026-10-18-03): commit-smoke the three base variants on rhrh's GPU
# (c027 and c040 first, c042 when a slot frees), check the base's markers, compare each list with the base's own smoke
# output, and write queue_line.txt. It does NOT append to reports/submit_queue.txt: the variant to queue is chosen after
# the 18 Oct reading (whichever child is then the base). Never submits. If this laptop restarts, rerun by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }   # stderr, so $(push ...) captures only the version
cli() { bash scripts/kg_rhrh.sh "$@"; }
declare -A BASEDIR=([c027]=enveda-exp002-c027-c026-fraggap [c040]=enveda-exp002-c040-c027-arbnoc-genr2 [c042]=enveda-exp002-c042-c040-gend)
declare -A MARK=([c027]="E2R2_APPLIED|v7c FRAG gap molecules" \
                 [c040]="switch_filter|GEN_APPLIED|ARB_APPLIED|E2R2_APPLIED|v7c FRAG gap molecules|child-028 E1 molecules scored" \
                 [c042]="switch_filter|GEN_APPLIED|ARB_APPLIED|E2R2_APPLIED|v7c FRAG gap molecules|child-028 E1 molecules scored")
push() {  # $1 base -> echoes version
  for i in $(seq 1 30); do
    out=$(cli kernels push -p "tmp/c047_${1}_e2deep_rhrh" 2>&1 | tail -2 | tr '\n' ' ')
    case "$out" in *successfully*) echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1; return 0 ;; esac
    say "c047-$1 push waiting: $(echo "$out" | cut -c1-90)"
    sleep 600
  done
  return 1
}
check() {  # $1 base $2 version
  local b=$1 v=$2 SLUG=enveda-exp002-c047-$1-e2deep
  for i in $(seq 1 150); do
    s=$(cli kernels status "rhrhrhrhrh/$SLUG" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$SLUG FAILED: $s"; return 3 ;; esac
    sleep 120
  done
  D=reports/val/$SLUG; mkdir -p "$D"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 cli kernels output "rhrhrhrhrh/$SLUG" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$SLUG missing csv/log"; return 4; }
  IFS='|' read -r -a ms <<< "${MARK[$b]}"
  for m in "${ms[@]}"; do grep -q -- "$m" "$L" || { say "$SLUG marker '$m' missing"; return 5; }; done
  grep -q "ARB_FAILED\|GEN_FAILED\|Traceback" "$L" && { say "$SLUG ARB_FAILED/GEN_FAILED/Traceback in log"; return 6; }
  [ $(($(wc -l < "$D/submission.csv") - 1)) -eq 400 ] || { say "$SLUG rows != 400"; return 7; }
  diffs=$(.venv/Scripts/python.exe -c "
import pandas as pd, sys
a = pd.read_csv('reports/val/${BASEDIR[$b]}/submission.csv').set_index('molecule_id').smiles
x = pd.read_csv('$D/submission.csv').set_index('molecule_id').smiles
c = a.index.intersection(x.index)
print(f'{int((a[c] != x[c]).sum())} lists / {int((a[c].str.split(\";\").str[0] != x[c].str.split(\";\").str[0]).sum())} top-1 differ of {len(c)}')")
  echo "rhrhrhrhrh/$SLUG|$v|$D/submission.csv|exp002 child-047 = child-${b#c} + public v51 engine-2 ranker recipe (max_depth 7, seed bags 6/8; dmitriigluzdov v51 / ghazarosbarseghyan91 v14); D-2026-10-18-03" > "$D/queue_line.txt"
  say "$SLUG v$v smoke OK vs base smoke: $diffs (queue line written, NOT queued)"
  return 0
}
v27=$(push c027) || { say "c047-c027 push failed"; exit 2; }
v40=$(push c040) || { say "c047-c040 push failed"; exit 2; }
say "c047 pushed on rhrh: c027 v$v27, c040 v$v40"
check c027 "$v27"
v42=$(push c042) || { say "c047-c042 push failed"; exit 2; }
say "c047-c042 pushed on rhrh v$v42"
check c040 "$v40"
check c042 "$v42"
exit 0
