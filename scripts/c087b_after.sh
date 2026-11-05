#!/usr/bin/env bash
# child-087 after the 7 Nov reset (D-2026-11-02-09, source fix D-2026-11-06-03): replaces the tail of exp191_after.sh,
# whose slot-2 kernel source (bgunshui/casmi26-scorer-train-public) can no longer be attached. Slot 2 is now the dataset
# bgunshui/casmi26-scorer-v2-model; the notebook is byte-identical. Build -> wait for 00:00 UTC 7 Nov -> push on
# rafiurrahman01 -> smoke -> queue. Restart-safe. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c087b: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe
pushk() { local w="$1" kd="$2" r i; needs_push_dir $w "$kd" || { say "restart guard: $kd already pushed"; return 0; }
  for i in $(seq 1 48); do r=$($w kernels push -p "$kd" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $kd"; return 0 ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($kd): $r"; sleep 1800; done; return 1; }

kaggle datasets status rafiurrahman01/enveda-exp191-real2 2>&1 | grep -q ready || { say "member dataset not ready: stop"; exit 1; }
$PY EXP/EXP002/kernels/build_c088.py enveda-exp191-real2 c087-m1-midx-nens3r | tee -a "$LOG"
KD=EXP/EXP002/kernels/c087_m1_midx_nens3r; S=enveda-exp002-c087-m1-midx-nens3r; Bs=enveda-exp002-c086-m1-pcn15k-midx-nens
grep -q 'casmi26-scorer-train-public' "$KD/kernel-metadata.json" && { say "dead kernel source still attached: stop"; exit 1; }
until [ "$(date -u +%Y%m%d%H)" -ge 2026110700 ]; do sleep 1800; done
pushk kaggle "$KD" || exit 1
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$Bs" "Exact V2 control|SUBMISSION READY|Documentation Prior: loaded|OURS BUNDLE READY|SIM BUNDLE READY|ENSEMBLE3 neural" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
L=reports/val/$S/$S.log
grep -o 'OURS BUNDLE READY[^\]*' "$L" | grep -q 'casmi26-scorer-v2-model' || { say "$S slot 2 is not bgunshui's retrain dataset: not queued"; exit 1; }
grep -o 'SIM BUNDLE READY[^\]*' "$L" | grep -q 'enveda-exp191-real2' || { say "$S slot 3 is not our member: not queued"; exit 1; }
grep -q 'restored_custom_after_error' "$L" && { say "$S final layer fell back to CUSTOM: not queued"; exit 1; }
grep -o 'MERGE.\{0,40\}' "$L" | grep -q 'applied' || { say "$S merge not applied: not queued"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c087b"; cat "$QL" >> "$Q"; say "queued $S"
