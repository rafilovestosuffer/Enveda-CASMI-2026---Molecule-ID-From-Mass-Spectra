#!/usr/bin/env bash
# child-093 after the 7 Nov reset (D-2026-11-06-05): child-087 + bgunshui v4 / v5 refits as scorer members 4-5.
# Build -> wait for child-087's push (or 03:00 UTC 7 Nov) -> push on rafiurrahman01 -> smoke -> slot checks -> queue.
# Restart-safe. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c093: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe
pushk() { local w="$1" kd="$2" r i; needs_push_dir $w "$kd" || { say "restart guard: $kd already pushed"; return 0; }
  for i in $(seq 1 48); do r=$($w kernels push -p "$kd" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $kd"; return 0 ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($kd): $r"; sleep 1800; done; return 1; }

kaggle datasets status rafiurrahman01/enveda-exp191-real2 2>&1 | grep -q ready || { say "member dataset not ready: stop"; exit 1; }
$PY EXP/EXP002/kernels/build_c093.py | tee -a "$LOG" | grep -q '^built' || { say "build failed: stop"; exit 1; }
KD=EXP/EXP002/kernels/c093_m1_midx_nens5; S=enveda-exp002-c093-m1-midx-nens5; Bs=enveda-exp002-c086-m1-pcn15k-midx-nens
until [ "$(date -u +%Y%m%d%H)" -ge 2026110700 ]; do sleep 1800; done
until grep -q 'c087b: pushed' "$LOG" || [ "$(date -u +%Y%m%d%H)" -ge 2026110703 ]; do sleep 600; done
pushk kaggle "$KD" || exit 1
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$Bs" "Exact V2 control|SUBMISSION READY|Documentation Prior: loaded|OURS BUNDLE READY|SIM BUNDLE READY|V4 BUNDLE READY|V5 BUNDLE READY|ENSEMBLE5 neural" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
L=reports/val/$S/$S.log
grep -o 'OURS BUNDLE READY[^\]*' "$L" | grep -q 'casmi26-scorer-v2-model' || { say "$S slot 2 is not bgunshui's v2 dataset: not queued"; exit 1; }
grep -o 'SIM BUNDLE READY[^\]*' "$L" | grep -q 'enveda-exp191-real2' || { say "$S slot 3 is not our member: not queued"; exit 1; }
grep -o 'V4 BUNDLE READY[^\]*' "$L" | grep -q 'scorer-v4-model.*width 256' || { say "$S slot 4 is not v4 at width 256: not queued"; exit 1; }
grep -o 'V5 BUNDLE READY[^\]*' "$L" | grep -q 'scorer-v5-model.*width 320' || { say "$S slot 5 is not v5 at width 320: not queued"; exit 1; }
grep -q 'restored_custom_after_error' "$L" && { say "$S final layer fell back to CUSTOM: not queued"; exit 1; }
grep -o 'MERGE.\{0,40\}' "$L" | grep -q 'applied' || { say "$S merge not applied: not queued"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c093"; cat "$QL" >> "$Q"; say "queued $S"
