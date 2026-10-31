#!/usr/bin/env bash
# Generic commit-smoke check (18 Oct 2026). Waits for <owner>/<slug> to COMPLETE (150 min max; SMOKE_WAIT_MIN overrides), downloads only
# submission.csv + logs, requires every marker (|-separated), rejects "PubChemLite CC0 skipped" / Traceback, checks the
# csv shape (400 rows, 1..25 candidates, unique ids), compares with <base_slug>'s smoke csv, and writes queue_line.txt.
# Never queues, never submits.
#   bash scripts/smoke_check.sh <owner> <slug> <base_slug> "<marker|marker>" "<submission message>"
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
O=$1; S=$2; B=$3; MARKS=$4; MSG=$5
cli() { if [ "$O" = rhrhrhrhrh ]; then bash scripts/kg_rhrh.sh "$@"; elif [ "$O" = shahedtheboss ]; then bash scripts/kg_k4.sh "$@"; else kaggle "$@"; fi; }
W=${SMOKE_WAIT_MIN:-150}
for i in $(seq 1 "$W"); do
  s=$(cli kernels status "$O/$S" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$S FAILED: $s"; exit 3 ;; esac
  sleep 60
done
case "$s" in *COMPLETE*) ;; *) say "$S not complete after $W min: $s"; exit 3 ;; esac
D=reports/val/$S; mkdir -p "$D"
for try in 1 2 3; do   # 24 Oct: a transient download failure failed two healthy smokes (c064b, c066); retry
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 cli kernels output "$O/$S" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && ls "$D"/*.log >/dev/null 2>&1 && break
  sleep 60
done
# 31 Oct: prefer the kernel's own log; c083 also writes bootstrap.log etc., and the first *.log by name was bootstrap.log
L="$D/$S.log"; [ -s "$L" ] || L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$S missing csv/log"; exit 4; }
IFS='|' read -r -a ms <<< "$MARKS"
for m in "${ms[@]}"; do grep -q -- "$m" "$L" || { say "$S marker '$m' missing"; exit 5; }; done
grep -q "PubChemLite CC0 skipped" "$L" && { say "$S PubChemLite block SKIPPED"; exit 5; }
grep -q "Traceback" "$L" && { say "$S Traceback in log"; exit 6; }
# The supervisor may already be running an older chain script. Enforce this
# source-specific check here too, when the smoke script is invoked after reset.
case "$S" in *t-c076-c064b-*)
  grep 'C3_INSERT_APPLIED' "$L" | grep -qE '"from_c76[\]?": [1-9]'   # 31 Oct: Kaggle's JSON log escapes the quotes (\"from_c76\") || { say "$S no confirmed child-076 insertion"; exit 6; }
  grep -q 'V pool error' "$L" && { say "$S worker collector error"; exit 6; }
  ;; esac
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
info=$(grep -o -E "\+ PubChemLite CC0 [0-9,]+ new structures|pool [0-9,]+ structures" "$L" | tr '\n' ';')
id=$S; [ "$O" = rhrhrhrhrh ] && id="$O/$S"
# k4 (shahedtheboss) runs are dry runs: never a queue line (D-2026-10-22-11)
if [ "$O" = shahedtheboss ]; then echo "$O/$S dry run OK|$MSG" > "$D/dryrun_ok.txt"; say "$S k4 dry run OK ($info) vs ${B#enveda-exp002-}: $dl lists / $d1 top-1 differ (not submittable)"; exit 0; fi
# 25 Oct: the queue line carries the kernel's CURRENT version (was hard-coded 1: c068 v2, V0 / V2 v2 would have been submitted as their dead v1)
if [ "$O" = rhrhrhrhrh ]; then VER=$(bash scripts/kg_rhrh.sh --py scripts/kernel_version.py "$O/$S" 2>/dev/null | grep -P "^\Q$O/$S\E	\d+$" | cut -f2)
else VER=$(/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts/python.exe scripts/kernel_version.py "$O/$S" 2>/dev/null | grep -P "^\Q$O/$S\E	\d+$" | cut -f2); fi
[ -n "$VER" ] || { say "$S version lookup failed: no queue line"; exit 8; }
echo "$id|$VER|$D/submission.csv|$MSG" > "$D/queue_line.txt"
say "$S v$VER smoke OK ($info) vs ${B#enveda-exp002-} smoke: $dl lists / $d1 top-1 differ (queue line written, NOT queued)"
exit 0
