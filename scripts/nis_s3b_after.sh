#!/usr/bin/env bash
# D-2026-10-31-13: re-run the expA184 S3 eval on k4 with the cap at 13.5 GPU-h (dataset shahedtheboss/enveda-nis-inputs
# re-versioned with that eval_nis.py). Same gates; never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) nis3b: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
K=shahedtheboss; KD=EXP/EXP002/nis/kernels; OUT=reports/val/nis/enveda-exp184-eval-b
status() { bash scripts/kg_k4.sh kernels status "$K/enveda-exp184-eval" 2>&1 | grep -v -i outdated | tail -1; }
H=$(bash scripts/kg_k4.sh --py scripts/gpu_quota.py 2>/dev/null | grep '^gpu_quota HOURS' | awk '{print $4}')
[ -n "$H" ] || { say "k4 GPU-h lookup failed"; exit 1; }
NIS_PILOT=enveda-exp184-s1-pilot .venv/Scripts/python.exe EXP/EXP002/nis/build_kernels.py --line-gpu-hours "$H" > /dev/null || { say "build failed"; exit 1; }
for i in $(seq 1 48); do
  r=$(bash scripts/kg_k4.sh kernels push -p "$KD/enveda-exp184-eval" 2>&1 | tail -1)
  case "$r" in *successfully*) say "pushed eval v-next (line GPU-h $H, cap 13.5)"; break ;; esac
  [ $((i % 6)) = 1 ] && say "eval push refused: $r"; sleep 1800
done
case "$r" in *successfully*) ;; *) say "gave up"; exit 1 ;; esac
sleep 300
while true; do s=$(status); case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac; sleep 300; done
mkdir -p "$OUT"; bash scripts/kg_k4.sh kernels output "$K/enveda-exp184-eval" -p "$OUT" --file-pattern '(eval_expA184)\.json$|\.log$' -o > /dev/null 2>&1
E=$(find $OUT -name eval_expA184.json | head -1)
say "S3 eval: $s; $(tr -d '\n' < "${E:-/dev/null}" | grep -o '"pass": [a-z]*\|"A_per_seed": {[^}]*}\|"B_pass": [a-z]*\|"C_pass": [a-z]*\|"C_n_dbdrop_mean_d": [-0-9.e]*\|"stop": [^,]*' | tr '\n' ' ')"
