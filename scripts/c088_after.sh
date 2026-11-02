#!/usr/bin/env bash
# D-2026-11-02-05: after expA189's guard and child-087's dataset, child-088 (three-model blend). Uploads B's
# final_model.pt + config_used.json as private dataset rafiurrahman01/enveda-exp189-simscorer (if child-087's chain has
# not), pushes the smoke on rafiurrahman01, checks the markers (slot 2 must be bgunshui's retrain), queues. FAIL / void reading -> nothing. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c088: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe; V=reports/val/exp189
until [ -s "$V/exp189_reading.json" ] || [ -e tmp/chains/exp189.done ]; do sleep 600; done
[ -s "$V/exp189_reading.json" ] || { say "expA189 gave no reading: nothing to build"; exit 0; }
# D-2026-11-02-04: the offline reading is a do-no-harm guard (self-test valid, both subset means >= -0.005)
P=$($PY -c "import json;d=json.load(open('$V/exp189_reading.json'));print('PASS' if (not d['void'] and d['R1']['mean']>=-0.005 and d['R2']['mean']>=-0.005) else 'FAIL')")
say "expA189 guard (D-2026-11-02-04): $P"
[ "$P" = PASS ] || { say "expA189 guard FAIL: no child"; exit 0; }
B=$(find "$V/k2in" -path '*casmi_spectrum_model_simscorer/final_model.pt' | head -1)
[ -n "$B" ] || { say "B final_model.pt not downloaded"; exit 1; }
DS=tmp/exp189_ds; mkdir -p "$DS/casmi_spectrum_model_simscorer"
cp "$B" "$(dirname "$B")/config_used.json" "$DS/casmi_spectrum_model_simscorer/"
md5sum "$DS"/casmi_spectrum_model_simscorer/* | tee -a "$LOG"
echo '{"title": "enveda exp189 simscorer", "id": "rafiurrahman01/enveda-exp189-simscorer", "licenses": [{"name": "other"}]}' > "$DS/dataset-metadata.json"
kaggle datasets status rafiurrahman01/enveda-exp189-simscorer 2>&1 | grep -q ready || {
  mkdir -p "/c/Users/Rafi/AppData/Local/Temp/.kaggle/uploads/C_/Users/Rafi/Desktop/ENVEDA-CASMI/tmp"
  kaggle datasets create -p "C:/Users/Rafi/Desktop/ENVEDA-CASMI/$DS" -r skip 2>&1 | tail -1
  until kaggle datasets status rafiurrahman01/enveda-exp189-simscorer 2>&1 | grep -q ready; do sleep 120; done; }
$PY EXP/EXP002/kernels/build_c088.py
KD=EXP/EXP002/kernels/c088_m1_midx_nens3; S=enveda-exp002-c088-m1-midx-nens3; Bs=enveda-exp002-c086-m1-pcn15k-midx-nens
if needs_push_dir kaggle "$KD"; then
  for i in $(seq 1 96); do
    r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $KD"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $r"; sleep 1800
  done
fi
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$Bs" "Exact V2 control|SUBMISSION READY|Documentation Prior: loaded|OURS BUNDLE READY|SIM BUNDLE READY|ENSEMBLE3 neural" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
L=reports/val/$S/$S.log
grep -o 'OURS BUNDLE READY[^\]*' "$L" | grep -q 'casmi26-scorer-train-public' || { say "$S did not load bgunshui's bundle in slot 2: not queued"; exit 1; }
grep -q 'restored_custom_after_error' "$L" && { say "$S final layer fell back to CUSTOM: not queued"; exit 1; }
grep -o 'MERGE.\{0,40\}' "$L" | grep -q 'applied' || { say "$S merge not applied: not queued"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c088"; cat "$QL" >> "$Q"; say "queued $S"
