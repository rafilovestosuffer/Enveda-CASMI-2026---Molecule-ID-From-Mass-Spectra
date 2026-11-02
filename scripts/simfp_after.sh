#!/usr/bin/env bash
# expA188 SIM-FP chain (D-2026-11-01-05 / -06 / -07): S1 kernel (rafiurrahman01, T4, image pinned to the scoring
# kernels') -> S2 TPU training kernel (S1 output attached) -> R1 CPU replay kernel -> simfp/rule.py. Restart-safe: every
# stage is skipped when its output is already here, and every push sits behind lib_restart.sh's guard. Never submits.
#   bash scripts/simfp_after.sh
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/simfp_after.log
say() { echo "$(date -u +%FT%TZ) simfp: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe
V2=reports/val/dfp-v2-simfp; V1=reports/val/dfp-pcwin-simfp
jget() { $PY -c "import json,sys; d=json.load(open(sys.argv[1])); print(d.get(sys.argv[2], ''))" "$1" "$2" 2>/dev/null; }

KG_rafiurrahman01=kaggle; KG_rhrhrhrhrh="bash scripts/kg_rhrh.sh"
kg() { local o="$1"; shift; local v="KG_$o"; ${!v} "$@"; }   # kg <owner> <kaggle args>
push() {   # push <kernel dir> [owner]; retries every 30 min for 24 h (TPU / session limits refuse while busy)
  local kd="$1" o="${2:-rafiurrahman01}" r i
  local v="KG_$o"
  needs_push_dir ${!v} "$kd" || { say "restart guard: $kd already pushed"; return 0; }
  for i in $(seq 1 48); do
    r=$(kg "$o" kernels push -p "$kd" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $kd"; return 0 ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($kd): $r"; sleep 1800
  done
  say "gave up pushing $kd"; return 1
}
follow() {   # follow <owner/slug> <out dir> <file regex>
  local k="$1" out="$2" pat="$3" s
  while true; do
    s=$(kg "${k%%/*}" kernels status "$k" 2>&1 | tail -1)
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
    sleep 300
  done
  say "$k: $s"
  mkdir -p "$out"
  kg "${k%%/*}" kernels output "$k" -p "$out" -o --file-pattern "$pat" 2>&1 | tail -1
  case "$s" in *COMPLETE*) return 0 ;; *) return 1 ;; esac
}

# --- S1 --------------------------------------------------------------------------------------------------------------
V0=reports/val/simfp-s01; K1=rafiurrahman01/enveda-exp002-simfp-s01
if [ ! -s "$V0/simfp/summary.json" ]; then
  push EXP/EXP002/simfp/kernels/enveda-exp002-simfp-s01 || exit 1
  follow "$K1" "$V0" '.*\.(log|json|txt)$' || say "S1 kernel did not complete"
fi
SUM="$V0/simfp/summary.json"; s1=$(jget "$SUM" status)
say "S1: store status '$s1', cover $(jget "$SUM" cover), spectra $(jget "$SUM" n_spectra), jobs $(jget "$SUM" n_jobs), t_pred $(jget "$SUM" t_pred) s"
[ "$s1" = OK ] || { say "S1 not OK: stop (D-2026-11-01-05 abort rule; not a reading)"; exit 1; }

# --- S2 --------------------------------------------------------------------------------------------------------------
# The same kernel is queued on rafiurrahman01 and (2 Nov, after 18 h in rafiurrahman01's TPU queue) on rhrhrhrhrh with
# the S1 store as a private dataset; code byte-identical. The first copy to COMPLETE is the S2 run; its owner runs R1.
KD2=EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-simfp; KD2R=EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-dfp-v2-simfp
if [ ! -s "$V2/dfp_out/dfp_v2_simfp_ev_summary.json" ]; then
  $PY EXP/EXP002/simfp/s2_build.py --s1 "$K1" | tee -a "$LOG" || { say "S2 build failed"; exit 1; }
  push "$KD2" || exit 1
  $PY EXP/EXP002/simfp/s2_build.py --owner rhrhrhrhrh --store_ds rhrhrhrhrh/enveda-simfp-s01-store | tee -a "$LOG"
  push "$KD2R" rhrhrhrhrh || exit 1
  W=""; dead=""
  while [ -z "$W" ]; do
    for o in rafiurrahman01 rhrhrhrhrh; do
      case " $dead " in *" $o "*) continue ;; esac
      s=$(kg $o kernels status $o/enveda-exp002-dfp-v2-simfp 2>&1 | tail -1)
      case "$s" in *COMPLETE*) W=$o; break ;; *ERROR*|*CANCEL*) say "S2 copy $o: $s"; dead="$dead $o" ;; esac
    done
    [ -z "$W" ] && [ "$(echo $dead | wc -w)" = 2 ] && { say "both S2 copies failed"; break; }
    [ -z "$W" ] && sleep 300
  done
  [ -n "$W" ] && { echo "$W" > "$V2.owner"; follow $W/enveda-exp002-dfp-v2-simfp "$V2" '.*\.(log|json|txt|parquet)$'; }     || { follow rafiurrahman01/enveda-exp002-dfp-v2-simfp "$V2" '.*\.(log|json|txt|parquet)$'; echo rafiurrahman01 > "$V2.owner"; }
  say "S2 run taken from $(cat "$V2.owner")"
fi
ls "$V2"/dfp_out/FAILED_phase* > /dev/null 2>&1 && { say "S2 phase failed: $(ls "$V2"/dfp_out/FAILED_phase*)"; exit 1; }
BEST=$(jget "$V2/dfp_out/dfp_v2_simfp_ev_summary.json" best_step)
[ -n "$BEST" ] || { say "S2: no best_step in the eval summary"; exit 1; }
say "S2 done; in-kernel selected snapshot $BEST"

# --- R1 --------------------------------------------------------------------------------------------------------------
O2=$(cat "$V2.owner" 2>/dev/null || echo rafiurrahman01)
if [ "$O2" = rafiurrahman01 ]; then
  KD1=EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-pcwin-simfp; R1ARGS=""
else
  KD1=EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-dfp-pcwin-simfp; R1ARGS="--owner $O2 --r2b_ds rhrhrhrhrh/enveda-dfp-v2-r2b-s18000"
fi
if [ ! -s "$V1/dfp_out/simfp/pcwin_per_molecule.csv" ]; then
  $PY EXP/EXP002/simfp/r1_build.py --best "$BEST" $R1ARGS | tee -a "$LOG" || { say "R1 build failed"; exit 1; }
  push "$KD1" "$O2" || exit 1
  follow $O2/enveda-exp002-dfp-pcwin-simfp "$V1" '.*\.(log|json|txt|csv)$' || say "R1 kernel did not complete"
fi
[ -s "$V1/dfp_out/simfp/pcwin_per_molecule.csv" ] && [ -s "$V1/dfp_out/r2b/pcwin_per_molecule.csv" ] || { say "R1 outputs missing"; exit 1; }

# --- reading -----------------------------------------------------------------------------------------------------------
$PY EXP/EXP002/simfp/rule.py --s2 "$V2/dfp_out" --r1 "$V1/dfp_out" 2>&1 | tee -a "$LOG"
say "reading written: reports/val/simfp_rule.json (apply D-2026-11-01-05: PASS -> child on Pick B; FAIL -> own-model lines end)"
