#!/usr/bin/env bash
# child-053 on c047c028 = c028 e1gap_lock + v51 e2deep + PubChemLite (pushed by hand on rhrh 18 Oct 21:19 UTC, v1).
# Wait for the commit, check the csv and every marker (base E2R2 / FragGap, child-028 E1, "+ PubChemLite CC0" and not
# "skipped"), compare with the c053-c047 smoke (only E1-gap molecules may differ), write queue_line.txt.
# Does NOT touch reports/submit_queue.txt. Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
S=enveda-exp002-c053-c047c028-pcl
B=enveda-exp002-c053-c047-pcl
for i in $(seq 1 60); do
  s=$(bash scripts/kg_rhrh.sh kernels status "rhrhrhrhrh/$S" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$S FAILED: $s"; exit 3 ;; esac
  sleep 60
done
case "$s" in *COMPLETE*) ;; *) say "$S not complete after 60 min: $s"; exit 3 ;; esac
D=reports/val/$S; mkdir -p "$D"
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 bash scripts/kg_rhrh.sh kernels output "rhrhrhrhrh/$S" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$S missing csv/log"; exit 4; }
for m in E2R2_APPLIED "v7c FRAG gap molecules" "child-028 E1 molecules scored" "+ PubChemLite CC0"; do
  grep -q -- "$m" "$L" || { say "$S marker '$m' missing"; exit 5; }
done
grep -q "PubChemLite CC0 skipped" "$L" && { say "$S PubChemLite block SKIPPED"; exit 5; }
grep -q "Traceback\|E1 FAILED" "$L" && { say "$S Traceback / E1 FAILED in log"; exit 6; }
chk=$(.venv/Scripts/python.exe -c "
import pandas as pd
s = pd.read_csv('$D/submission.csv', dtype=str, keep_default_na=False)
n = s.smiles.str.split(';').map(len)
a = pd.read_csv('reports/val/$B/submission.csv', dtype=str, keep_default_na=False).set_index('molecule_id').smiles
x = s.set_index('molecule_id').smiles
c = a.index.intersection(x.index)
print(len(s), int((n > 25).sum()), int((s.smiles.str.strip() == '').sum()), int(s.molecule_id.is_unique),
      int((a[c] != x[c]).sum()), int((a[c].str.split(';').str[0] != x[c].str.split(';').str[0]).sum()))")
read -r rows over empty uniq dl d1 <<< "$chk"
[ "$rows" = 400 ] && [ "$over" = 0 ] && [ "$empty" = 0 ] && [ "$uniq" = 1 ] || { say "$S bad csv: $chk"; exit 7; }
e1=$(grep -o -E "child-028 E1 molecules scored [0-9]+|v7c FRAG gap molecules [0-9]+ of [0-9]+|\+ PubChemLite CC0 [0-9,]+ new structures" "$L" | tr '\n' ';')
echo "rhrhrhrhrh/$S|1|$D/submission.csv|exp002 child-053 = child-028 e1gap_lock + v51 e2deep (child-047) + PubChemLite CC0 in engine 2 (v14 block, Hongbin Gu / ahmedberatozer); E1-gap reading vs c053-c047; D-2026-10-18-13" > "$D/queue_line.txt"
say "$S v1 smoke OK ($e1) vs c053-c047 smoke: $dl lists / $d1 top-1 differ (queue line written, NOT queued)"
exit 0
