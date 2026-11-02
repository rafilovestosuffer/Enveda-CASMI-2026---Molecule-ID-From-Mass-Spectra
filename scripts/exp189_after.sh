#!/usr/bin/env bash
# expA189 SIM-SCORER chain (D-2026-11-02-02): K1 prepare (rafiurrahman01 CPU kernel) -> stage the prepared cache, the
# kit's training files and bgunshui's holdout model (A) as one private HF dataset -> K2 (train + one-shot reading) on a
# Colab T4 through the gpu tool (account 3 has not accepted the competition rules; rafiurrahman01's GPU hours are
# spent). Restart-safe: each stage is skipped once its output exists. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/exp189_after.log
say() { echo "$(date -u +%FT%TZ) exp189: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
K1=rafiurrahman01/enveda-exp189-prep; ST=E:/runs/enveda-simscorer/hf_k2; GPU=/c/Users/Rafi/tools/gpu.cmd
V=reports/val/exp189; mkdir -p "$V"
source scripts/lib_restart.sh
KIN="bash scripts/kg_in.sh"; K1I=inshaallah001/enveda-exp189-prep; K2I=inshaallah001/enveda-exp189-train
wait_k() { local s; while true; do s=$($1 kernels status $2 2>&1 | tail -1); case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) echo "$s"; return ;; esac; sleep 300; done; }
# --- primary path (D-2026-11-02-02 compute): K2 on account 3's Kaggle T4 (rules accepted 2 Nov), reading the
# rafiurrahman01 K1 cache uploaded as private dataset inshaallah001/enveda-exp189-cache (md5s E:/runs/enveda-simscorer/cache_md5.txt)
if [ ! -s "$V/exp189_reading.json" ] && [ ! -s "$V/run_name.txt" ]; then
  until $KIN datasets status inshaallah001/enveda-exp189-cache 2>&1 | tail -1 | grep -q ready; do sleep 300; done
  KD=EXP/EXP002/simscorer/kernels/in-enveda-exp189-train
  if needs_push_dir $KIN "$KD"; then
    for i in $(seq 1 48); do
      r=$($KIN kernels push -p "$KD" 2>&1 | tail -1)
      case "$r" in *successfully*) say "K2 pushed on account 3"; break ;; esac
      [ $((i % 4)) = 1 ] && say "K2 push refused: $r"; sleep 1800
    done
  fi
  s=$(wait_k "$KIN" $K2I); say "K2 (account 3): $s"
  $KIN kernels output $K2I -p "$V/k2in" -o --file-pattern '.*\.(log|json|csv|pt)$' > /dev/null 2>&1
  R=$(find "$V/k2in" -name exp189_reading.json | head -1)
  if [ -n "$R" ]; then
    cp "$R" "$(dirname "$R")/exp189_per_molecule.csv" "$V/"
    say "READING: $(tr -d '
 ' < "$V/exp189_reading.json" | cut -c1-700)"; exit 0
  fi
  say "account-3 K2 gave no reading ($s; a budget stop or crash is not a reading): stop"; exit 1
fi
[ -s "$V/exp189_reading.json" ] && { say "reading already present"; exit 0; }
# --- K1
if [ ! -s "$ST/cache_sim/cfg_k1.json" ]; then
  while true; do
    s=$(kaggle kernels status $K1 2>&1 | tail -1)
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
    sleep 300
  done
  say "K1: $s"
  kaggle kernels output $K1 -p "$V" -o --file-pattern '.*\.log$' 2>&1 | tail -1
  case "$s" in *COMPLETE*) ;; *) say "K1 did not complete: stop"; exit 1 ;; esac
  grep -q K1_DONE "$V"/*.log || { say "K1 log has no K1_DONE: stop"; exit 1; }
  mkdir -p "$ST"
  for i in 1 2 3; do
    kaggle kernels output $K1 -p "$ST" -o --file-pattern 'cache_sim/.*' 2>&1 | tail -1
    [ -s "$ST/cache_sim/cfg_k1.json" ] && [ -s "$ST/cache_sim/peaks.bin" ] && break
    sleep 600
  done
  [ -s "$ST/cache_sim/cfg_k1.json" ] || { say "K1 cache download failed"; exit 1; }
fi
say "K1 cache: $(du -sh "$ST/cache_sim" | cut -f1)"
# --- A (bgunshui's holdout model + candidate sets) and the kit's training files
if [ ! -s "$ST/casmi_spectrum_model_ours_v2/best_validation_model.pt" ]; then
  kaggle kernels output bgunshui/casmi26-scorer-train-public -p "$ST" -o \
    --file-pattern 'casmi_spectrum_model_ours_v2/(best_validation_model\.pt|validation_candidates\.npz|validation_predictions\.csv)$' 2>&1 | tail -1
fi
mkdir -p "$ST/casmi_spectrum_model_v1"; cp tmp/kit/{train.py,model.py,features.py,prepare.py,config.json} "$ST/casmi_spectrum_model_v1/"
rm -f "$ST"/*.log
# --- HF upload (resumable) and Colab run
if [ ! -s "$V/hf_done.txt" ]; then
  r=$($GPU data push "$ST" enveda-exp189-k2 2>&1 | tee -a "$LOG")
  echo "$r" | grep -q "^DONE " && date -u > "$V/hf_done.txt" || { say "HF push failed: $(echo "$r" | tail -1)"; exit 1; }
fi
cp EXP/EXP002/simscorer/kernels/enveda-exp189-train/enveda_exp189_train.py EXP/EXP002/simscorer/colab/
for i in $(seq 1 48); do   # a Colab slot may be busy: retry every 30 min for 24 h
  [ -s "$V/run_name.txt" ] && break
  r=$($GPU run EXP/EXP002/simscorer/colab/job.yaml --colab 2>&1 | tee -a "$LOG")
  n=$(echo "$r" | grep '^STARTED' | grep -o 'k2-[0-9-]*-s[0-9]*' | head -1)
  [ -n "$n" ] && { echo "$n" > "$V/run_name.txt"; say "K2 launched: $n"; break; }
  [ $((i % 4)) = 1 ] && say "K2 not started: $(echo "$r" | tail -1)"; sleep 1800
done
[ -s "$V/run_name.txt" ] || { say "K2 never started"; exit 1; }
RUN=$(cat "$V/run_name.txt"); RD=E:/runs/enveda-simscorer/$RUN
while true; do
  $GPU pull > /dev/null 2>&1
  st=$(/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe -c "import json;print(json.load(open('$RD/run.json')).get('status',''))" 2>/dev/null)
  case "$st" in complete|error|lost) break ;; esac
  sleep 600
done
say "K2 $RUN: $st"
[ -s "$RD/outputs/exp189_reading.json" ] || { say "no reading file (status $st; a lost or budget-stopped run is not a reading)"; exit 1; }
cp "$RD/outputs/exp189_reading.json" "$RD/outputs/exp189_per_molecule.csv" "$V/"
say "READING: $(cat "$V/exp189_reading.json" | tr -d '\n ' | cut -c1-600)"
