#!/usr/bin/env bash
# expA191 (D-2026-11-02-09): real-data-only third scorer member on shahedtheboss: K1 prep (CPU) -> K2 train + guard
# reading (T4) -> guard pass: member uploaded as rafiurrahman01/enveda-exp191-real2 -> child-087 (three-model blend)
# smoke on rafiurrahman01 -> queue. Restart-safe. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) exp191: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe; V=reports/val/exp191; mkdir -p "$V"; K4="bash scripts/kg_k4.sh"
wait_k() { local s; while true; do s=$($1 kernels status $2 2>&1 | tail -1); case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) echo "$s"; return ;; esac; sleep 300; done; }
pushk() { local w="$1" kd="$2" r i; needs_push_dir $w "$kd" || { say "restart guard: $kd already pushed"; return 0; }
  for i in $(seq 1 48); do r=$($w kernels push -p "$kd" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $kd"; return 0 ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($kd): $r"; sleep 1800; done; return 1; }
if [ ! -s "$V/exp191_reading.json" ]; then
  s=$(wait_k "$K4" shahedtheboss/enveda-exp191-prep); say "K1: $s"
  case "$s" in *COMPLETE*) ;; *) say "K1 failed: stop"; exit 1 ;; esac
  pushk "$K4" EXP/EXP002/simscorer/kernels/k4-enveda-exp191-train || exit 1
  s=$(wait_k "$K4" shahedtheboss/enveda-exp191-train); say "K2: $s"
  $K4 kernels output shahedtheboss/enveda-exp191-train -p "$V/k2" -o --file-pattern '.*\.(log|json|csv|pt)$' > /dev/null 2>&1
  R=$(find "$V/k2" -name exp191_reading.json | head -1)
  [ -n "$R" ] || { say "no reading ($s): stop"; exit 1; }
  cp "$R" "$(dirname "$R")/exp191_per_molecule.csv" "$V/"
fi
say "READING: $(tr -d '\n ' < "$V/exp191_reading.json" | cut -c1-700)"
P=$($PY -c "import json;d=json.load(open('$V/exp191_reading.json'));print('PASS' if (not d['void'] and d['R1']['mean']>=-0.005 and d['R2']['mean']>=-0.005) else 'FAIL')")
say "guard (D-2026-11-02-09): $P"
[ "$P" = PASS ] || { say "guard FAIL: no child"; exit 0; }
B=$(find "$V/k2" -path '*casmi_spectrum_model_real2/final_model.pt' | head -1); [ -n "$B" ] || { say "member final_model.pt missing"; exit 1; }
# files at the dataset root: `datasets create -r skip` drops sub-folders ("Please upload at least one file", 2-3 Nov)
DS=tmp/exp191_ds_flat; mkdir -p "$DS"; cp "$B" "$(dirname "$B")/config_used.json" "$DS/"
md5sum "$DS"/final_model.pt "$DS"/config_used.json | tee -a "$LOG"
echo '{"title": "enveda exp191 real2", "id": "rafiurrahman01/enveda-exp191-real2", "licenses": [{"name": "other"}]}' > "$DS/dataset-metadata.json"
kaggle datasets status rafiurrahman01/enveda-exp191-real2 2>&1 | grep -q ready || {
  mkdir -p "/c/Users/Rafi/AppData/Local/Temp/.kaggle/uploads/C_/Users/Rafi/Desktop/ENVEDA-CASMI/tmp"
  kaggle datasets create -p "C:/Users/Rafi/Desktop/ENVEDA-CASMI/$DS" -r skip 2>&1 | tail -1
  until kaggle datasets status rafiurrahman01/enveda-exp191-real2 2>&1 | grep -q ready; do sleep 120; done; }
$PY EXP/EXP002/kernels/build_c088.py enveda-exp191-real2 c087-m1-midx-nens3r
KD=EXP/EXP002/kernels/c087_m1_midx_nens3r; S=enveda-exp002-c087-m1-midx-nens3r; Bs=enveda-exp002-c086-m1-pcn15k-midx-nens
# D-2026-11-03-01: rafiurrahman01's last GPU-hours went to child-089; child-087 smokes after the 7 Nov 00:00 UTC reset
until [ "$(date -u +%Y%m%d%H)" -ge 2026110700 ]; do sleep 1800; done
pushk kaggle "$KD" || exit 1
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$Bs" "Exact V2 control|SUBMISSION READY|Documentation Prior: loaded|OURS BUNDLE READY|SIM BUNDLE READY|ENSEMBLE3 neural" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
L=reports/val/$S/$S.log
grep -o 'OURS BUNDLE READY[^\]*' "$L" | grep -q 'casmi26-scorer-train-public' || { say "$S slot 2 is not bgunshui's retrain: not queued"; exit 1; }
grep -o 'SIM BUNDLE READY[^\]*' "$L" | grep -q 'enveda-exp191-real2' || { say "$S slot 3 is not our member: not queued"; exit 1; }
grep -q 'restored_custom_after_error' "$L" && { say "$S final layer fell back to CUSTOM: not queued"; exit 1; }
grep -o 'MERGE.\{0,40\}' "$L" | grep -q 'applied' || { say "$S merge not applied: not queued"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c087"; cat "$QL" >> "$Q"; say "queued $S"
