#!/usr/bin/env bash
# expA194 (D-2026-11-03-07): four more real-data scorer members on shahedtheboss's TPU host (CPU training) -> expA191's
# guard per member -> flat dataset rafiurrahman01/enveda-exp194-members (expA191 member + passing members) -> child-092
# (slot 3 = z-mean of the members) -> after the 7 Nov reset: smoke on rafiurrahman01 -> queue. Restart-safe. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) exp194: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe; V=reports/val/exp194; mkdir -p "$V"; K4="bash scripts/kg_k4.sh"; KN=shahedtheboss/enveda-exp194-members
wait_k() { local s; while true; do s=$($1 kernels status $2 2>&1 | tail -1); case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) echo "$s"; return ;; esac; sleep 300; done; }
pushk() { local w="$1" kd="$2" r i; needs_push_dir $w "$kd" || { say "restart guard: $kd already pushed"; return 0; }
  for i in $(seq 1 48); do r=$($w kernels push -p "$kd" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $kd"; return 0 ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($kd): $r"; sleep 1800; done; return 1; }
if [ ! -s "$V/exp194_reading.json" ]; then
  s=$(wait_k "$K4" $KN); say "kernel: $s"
  $K4 kernels output $KN -p "$V/out" -o --file-pattern '.*\.(log|json|csv|pt)$' > /dev/null 2>&1
  R=$(find "$V/out" -name exp194_reading.json | head -1)
  [ -n "$R" ] || { say "no reading ($s): stop (a budget stop or crash is not a reading)"; exit 1; }
  cp "$R" "$V/"
fi
say "READING: $(tr -d '\n ' < "$V/exp194_reading.json" | cut -c1-900)"
PASS=$($PY -c "import json;d=json.load(open('$V/exp194_reading.json'));print(' '.join(s for s,r in d['members'].items() if r.get('PASS')))")
say "guard (D-2026-11-02-09) passing seeds: [${PASS}]"
[ -n "$PASS" ] || { say "no member passed: no child-092 (child-087 stands alone)"; exit 0; }
DS=tmp/exp194_ds; mkdir -p "$DS"; rm -f "$DS"/final_model_*.pt
cp tmp/exp191_ds_flat/final_model.pt "$DS/final_model_20261024.pt"; cp tmp/exp191_ds_flat/config_used.json "$DS/config_used.json"
for s in $PASS; do
  M=$(find "$V/out" -path "*casmi_spectrum_model_m$s/final_model.pt" | head -1); C=$(dirname "$M")/config_used.json
  [ -n "$M" ] && [ -s "$C" ] || { say "member $s files missing locally: stop"; exit 1; }
  cmp -s "$C" "$DS/config_used.json" || { say "member $s config_used.json differs from expA191's: stop"; exit 1; }
  cp "$M" "$DS/final_model_$s.pt"
done
N=$(ls "$DS"/final_model_*.pt | wc -l); md5sum "$DS"/* | tee -a "$LOG"
echo '{"title": "enveda exp194 members", "id": "rafiurrahman01/enveda-exp194-members", "licenses": [{"name": "other"}]}' > "$DS/dataset-metadata.json"
kaggle datasets status rafiurrahman01/enveda-exp194-members 2>&1 | grep -q ready || {
  mkdir -p "/c/Users/Rafi/AppData/Local/Temp/.kaggle/uploads/C_/Users/Rafi/Desktop/ENVEDA-CASMI/tmp"
  kaggle datasets create -p "C:/Users/Rafi/Desktop/ENVEDA-CASMI/$DS" 2>&1 | tail -1
  for i in $(seq 1 60); do kaggle datasets status rafiurrahman01/enveda-exp194-members 2>&1 | grep -q ready && break; sleep 60; done
  kaggle datasets status rafiurrahman01/enveda-exp194-members 2>&1 | grep -q ready || { say "dataset not ready: stop"; exit 1; }; }
$PY EXP/EXP002/kernels/build_c092.py enveda-exp194-members "$N" | tee -a "$LOG"
KD=EXP/EXP002/kernels/c092_m1_midx_nens3r_mem; S=enveda-exp002-c092-m1-midx-nens3r-mem; Bs=enveda-exp002-c086-m1-pcn15k-midx-nens
until [ "$(date -u +%Y%m%d%H)" -ge 2026110700 ]; do sleep 1800; done   # GPU reset
pushk kaggle "$KD" || exit 1
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$Bs" "Exact V2 control|SUBMISSION READY|Documentation Prior: loaded|OURS BUNDLE READY|SIM BUNDLE READY|ENSEMBLE3 neural" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
L=reports/val/$S/$S.log
grep -o 'OURS BUNDLE READY[^\]*' "$L" | grep -q 'casmi26-scorer-train-public' || { say "$S slot 2 is not bgunshui's retrain: not queued"; exit 1; }
grep -o 'SIM BUNDLE READY[^\]*' "$L" | grep -q "READY $N members" || { say "$S slot 3 does not hold $N members: not queued"; exit 1; }
grep -q 'restored_custom_after_error' "$L" && { say "$S final layer fell back to CUSTOM: not queued"; exit 1; }
grep -o 'MERGE.\{0,40\}' "$L" | grep -q 'applied' || { say "$S merge not applied: not queued"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c092"; cat "$QL" >> "$Q"; say "queued $S"
