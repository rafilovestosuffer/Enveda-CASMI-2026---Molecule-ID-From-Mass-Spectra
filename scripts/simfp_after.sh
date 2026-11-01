#!/usr/bin/env bash
# expA188 SIM-FP chain (D-2026-11-01-05 / -06 / -07): S1 (gpu-tool run on rafiurrahman01) -> S2 TPU training kernel
# (rafiurrahman01, the S1 kernel output attached) -> R1 CPU replay kernel -> simfp/rule.py. Restart-safe: every stage is
# skipped when its output is already here, and every push sits behind lib_restart.sh's guard. Never submits.
#   bash scripts/simfp_after.sh <S1 run name, e.g. s01-full-1101-1800-s0>
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/simfp_after.log
say() { echo "$(date -u +%FT%TZ) simfp: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe
RUN="$1"; RD="E:/runs/enveda-simfp/$RUN"
V2=reports/val/dfp-v2-simfp; V1=reports/val/dfp-pcwin-simfp
jget() { $PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(d.get(sys.argv[2], ''))" "$1" "$2" 2>/dev/null; }

push() {   # push <kernel dir>; retries every 30 min for 24 h (TPU / session limits refuse while busy)
  local kd="$1" r i
  needs_push_dir kaggle "$kd" || { say "restart guard: $kd already pushed"; return 0; }
  for i in $(seq 1 48); do
    r=$(kaggle kernels push -p "$kd" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $kd"; return 0 ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($kd): $r"; sleep 1800
  done
  say "gave up pushing $kd"; return 1
}
follow() {   # follow <owner/slug> <out dir> <file regex>
  local k="$1" out="$2" pat="$3" s
  while true; do
    s=$(kaggle kernels status "$k" 2>&1 | tail -1)
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
    sleep 300
  done
  say "$k: $s"
  mkdir -p "$out"
  kaggle kernels output "$k" -p "$out" -o --file-pattern "$pat" 2>&1 | tail -1
  case "$s" in *COMPLETE*) return 0 ;; *) return 1 ;; esac
}

# --- S1 --------------------------------------------------------------------------------------------------------------
while true; do
  /c/Users/Rafi/tools/gpu.cmd pull > /dev/null 2>&1
  st=$(jget "$RD/run.json" status)
  case "$st" in complete|failed|error|cancelled|lost) break ;; esac
  sleep 600
done
SUM=$(ls "$RD"/outputs/summary.json "$RD"/outputs/*/summary.json 2>/dev/null | head -1)
s1=$(jget "$SUM" status)
say "S1 $RUN: run $st, store status '$s1', cover $(jget "$SUM" cover), spectra $(jget "$SUM" n_spectra)"
[ "$s1" = OK ] || { say "S1 not OK: stop (D-2026-11-01-05 abort rule; not a reading)"; exit 1; }
K1=$(jget "$RD/run.json" kernel)

# --- S2 --------------------------------------------------------------------------------------------------------------
KD2=EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-simfp
if [ ! -s "$V2/dfp_out/dfp_v2_simfp_ev_summary.json" ]; then
  $PY EXP/EXP002/simfp/s2_build.py --s1 "$K1" | tee -a "$LOG" || { say "S2 build failed"; exit 1; }
  push "$KD2" || exit 1
  follow rafiurrahman01/enveda-exp002-dfp-v2-simfp "$V2" '.*\.(log|json|txt|parquet)$' || say "S2 kernel did not complete"
fi
ls "$V2"/dfp_out/FAILED_phase* > /dev/null 2>&1 && { say "S2 phase failed: $(ls "$V2"/dfp_out/FAILED_phase*)"; exit 1; }
BEST=$(jget "$V2/dfp_out/dfp_v2_simfp_ev_summary.json" best_step)
[ -n "$BEST" ] || { say "S2: no best_step in the eval summary"; exit 1; }
say "S2 done; in-kernel selected snapshot $BEST"

# --- R1 --------------------------------------------------------------------------------------------------------------
KD1=EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-pcwin-simfp
if [ ! -s "$V1/dfp_out/simfp/pcwin_per_molecule.csv" ]; then
  $PY EXP/EXP002/simfp/r1_build.py --best "$BEST" | tee -a "$LOG" || { say "R1 build failed"; exit 1; }
  push "$KD1" || exit 1
  follow rafiurrahman01/enveda-exp002-dfp-pcwin-simfp "$V1" '.*\.(log|json|txt|csv)$' || say "R1 kernel did not complete"
fi
[ -s "$V1/dfp_out/simfp/pcwin_per_molecule.csv" ] && [ -s "$V1/dfp_out/r2b/pcwin_per_molecule.csv" ] || { say "R1 outputs missing"; exit 1; }

# --- reading -----------------------------------------------------------------------------------------------------------
$PY EXP/EXP002/simfp/rule.py --s2 "$V2/dfp_out" --r1 "$V1/dfp_out" 2>&1 | tee -a "$LOG"
say "reading written: reports/val/simfp_rule.json (apply D-2026-11-01-05: PASS -> child on Pick B; FAIL -> own-model lines end)"
