#!/usr/bin/env bash
# child-052 (verbatim ahmedberatozer v14-pubchemlite, Rafi) and child-053 (c027 / c047 + PubChemLite in engine 2, rhrh):
# the three commit smokes were pushed by hand on 18 Oct 14:36 UTC (v1 each). Wait for each run, check the csv, the
# PubChemLite marker (the block falls back silently, so "+ PubChemLite CC0" must be in the log and "skipped" must not),
# the base's markers, compare each list with the base's own smoke output, and write queue_line.txt.
# It does NOT append to reports/submit_queue.txt (the queue is rebuilt by hand after these checks). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
cli() { if [ "$1" = rhrhrhrhrh ]; then shift; bash scripts/kg_rhrh.sh "$@"; else shift; kaggle "$@"; fi; }
declare -A BASE=([enveda-exp002-c052-v14-pcl]=enveda-exp002-c027-c026-fraggap
                 [enveda-exp002-c053-c027-pcl]=enveda-exp002-c027-c026-fraggap
                 [enveda-exp002-c053-c047-pcl]=enveda-exp002-c047-c027-e2deep)
declare -A MSG=(
 [enveda-exp002-c052-v14-pcl]="exp002 child-052 = verbatim fork of ahmedberatozer casmi26-v14-pubchemlite (v13 0.451 + PubChemLite CC0 in engine 2, from guhongbin v447; author team 0.455); public calibration, D-2026-10-18-12"
 [enveda-exp002-c053-c027-pcl]="exp002 child-053 = child-027 + PubChemLite CC0 structures in engine 2's pool (v14 block, Hongbin Gu / ahmedberatozer; franciscoangulo CC0); D-2026-10-18-12"
 [enveda-exp002-c053-c047-pcl]="exp002 child-053 = child-047 (c027 + v51 e2deep) + PubChemLite CC0 structures in engine 2's pool (v14 block, Hongbin Gu / ahmedberatozer); D-2026-10-18-12")
check() {  # $1 owner $2 slug $3 version
  local o=$1 S=$2 v=$3
  for i in $(seq 1 150); do
    s=$(cli "$o" kernels status "$o/$S" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$S FAILED: $s"; return 3 ;; esac
    sleep 120
  done
  D=reports/val/$S; mkdir -p "$D"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 cli "$o" kernels output "$o/$S" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$S missing csv/log"; return 4; }
  grep -q "+ PubChemLite CC0" "$L" || { say "$S PubChemLite marker missing"; return 5; }
  grep -q "PubChemLite CC0 skipped" "$L" && { say "$S PubChemLite block SKIPPED"; return 5; }
  for m in E2R2_APPLIED "v7c FRAG gap molecules"; do grep -q -- "$m" "$L" || { say "$S marker '$m' missing"; return 5; }; done
  grep -q "Traceback" "$L" && { say "$S Traceback in log"; return 6; }
  chk=$(.venv/Scripts/python.exe -c "
import pandas as pd
s = pd.read_csv('$D/submission.csv', dtype=str, keep_default_na=False)
n = s.smiles.str.split(';').map(len)
a = pd.read_csv('reports/val/${BASE[$S]}/submission.csv', dtype=str, keep_default_na=False).set_index('molecule_id').smiles
x = s.set_index('molecule_id').smiles
c = a.index.intersection(x.index)
print(len(s), int((n > 25).sum()), int((s.smiles.str.strip() == '').sum()), int(s.molecule_id.is_unique),
      int((a[c] != x[c]).sum()), int((a[c].str.split(';').str[0] != x[c].str.split(';').str[0]).sum()))")
  read -r rows over empty uniq dl d1 <<< "$chk"
  [ "$rows" = 400 ] && [ "$over" = 0 ] && [ "$empty" = 0 ] && [ "$uniq" = 1 ] || { say "$S bad csv: $chk"; return 7; }
  pool=$(grep -o -E "\+ PubChemLite CC0 [0-9,]+ new structures|pool [0-9,]+ structures" "$L" | tr '\n' ';')
  id=$S; [ "$o" = rhrhrhrhrh ] && id="rhrhrhrhrh/$S"
  echo "$id|$v|$D/submission.csv|${MSG[$S]}" > "$D/queue_line.txt"
  say "$S v$v smoke OK ($pool) vs ${BASE[$S]#enveda-exp002-} smoke: $dl lists / $d1 top-1 differ (queue line written, NOT queued)"
  return 0
}
check rafiurrahman01 enveda-exp002-c052-v14-pcl 1
check rhrhrhrhrh enveda-exp002-c053-c027-pcl 1
check rhrhrhrhrh enveda-exp002-c053-c047-pcl 1
exit 0
