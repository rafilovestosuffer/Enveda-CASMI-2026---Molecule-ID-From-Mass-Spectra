#!/usr/bin/env bash
# D-2026-11-03-02: after the 7 Nov GPU reset, push child-090 (child-089 with r3p kinds CH2 / CH2O) on rafiurrahman01, smoke it against child-086 with the
# registered extra checks, and queue it. Restart-safe; never submits (daily_submit.sh + submit_gate.py do that).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c090: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
Q=reports/submit_queue.txt; KD=EXP/EXP002/kernels/c090_m1_midx_nens_r3pk; S=enveda-exp002-c090-m1-midx-nens-r3pk; B=enveda-exp002-c086-m1-pcn15k-midx-nens
until [ "$(date -u +%Y%m%d%H)" -ge 2026110700 ]; do sleep 1800; done   # GPU reset (D-2026-11-03-02)
if needs_push_dir kaggle "$KD"; then
  for i in $(seq 1 96); do
    r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $KD"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $r"; sleep 1800
  done
  case "$r" in *successfully*) ;; *) say "gave up pushing"; exit 1 ;; esac
else say "restart guard: $KD already pushed"; fi
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$B" "Exact V2 control|SUBMISSION READY|Documentation Prior: loaded|OURS BUNDLE READY|ENSEMBLE neural|r3p-ours] done" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
L=reports/val/$S/$S.log
grep -q "r3p-ours\] overlay failed" "$L" && { say "$S r3p overlay failed: not queued"; exit 1; }
grep -Eq 'inserted[^0-9]{1,6}[1-9]' "$L" || { say "$S r3p inserted nothing: not queued"; exit 1; }
say "$S r3p: $(grep -o 'r3p-ours\] done:[^\]*' "$L" | head -1)"
grep -q 'restored_custom_after_error' "$L" && { say "$S final layer fell back to CUSTOM: not queued"; exit 1; }
grep -o 'MERGE.\{0,40\}' "$L" | grep -q 'applied' || { say "$S merge not applied: not queued"; exit 1; }
d1=$(.venv/Scripts/python.exe -c "
import pandas as pd
a=pd.read_csv('reports/val/$B/submission.csv',dtype=str,keep_default_na=False).set_index('molecule_id').smiles.str.split(';').str[0]
b=pd.read_csv('reports/val/$S/submission.csv',dtype=str,keep_default_na=False).set_index('molecule_id').smiles.str.split(';').str[0]
print(int((a!=b[a.index]).sum()))")
[ "$d1" = 0 ] || { say "$S top-1 differs from child-086 on $d1 lists (rank 1 must be unchanged): not queued"; exit 1; }
say "$S: $(grep -o 'Documentation Prior: reordered[^\]*\|InChIKey14 Deduplication[^\]*\|Final layer:[^\]*' "$L" | tr '\n' ' ')"
QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c090"; cat "$QL" >> "$Q"; say "queued $S"
