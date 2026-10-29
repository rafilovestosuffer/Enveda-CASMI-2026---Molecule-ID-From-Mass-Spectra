#!/usr/bin/env bash
# expA184 reopened (D-2026-10-29-03 / D-2026-10-28-05): S1 pilot then S2 seeds on k4. Restart-safe; never submits.
# 1. Follow the TPU-host pilot shahedtheboss/enveda-exp184-s1-cpu. While it is still QUEUED, try every 30 min to push
#    the GPU pilot enveda-exp184-s1-pilot on k4 (refused until the weekly GPU reset); once that push succeeds the queued
#    TPU kernel is deleted. Whichever pilot runs is followed to COMPLETE and its outputs are downloaded.
# 2. S1 verdict PASS -> S2 kernels regenerated with that pilot (NIS_PILOT) and train-s0 + train-s1 pushed on k4 GPU;
#    train-s2 only after seed 0 completes without a KILL. KILL or ERROR -> stop (no retuning). The eval kernel (S3)
#    needs --line-gpu-hours from session accounting and is pushed by hand.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) nis: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
K=shahedtheboss; KD=EXP/EXP002/nis/kernels; OUT=reports/val/nis
status() { bash scripts/kg_k4.sh kernels status "$K/$1" 2>&1 | grep -v -i outdated | tail -1 | sed 's/.*status "//; s/"$//'; }
fetch() {  # fetch <slug>: verdict / metrics / logs of a finished kernel (never the 1+ GB S0 or model files)
  mkdir -p "$OUT/$1"
  bash scripts/kg_k4.sh kernels output "$K/$1" -p "$OUT/$1" --file-pattern '(verdict|metrics|manifest_sha256|freeze)\.json$|\.log$' \
    > /dev/null 2>&1
  find "$OUT/$1" -path '*fragx*' -name verdict.json | head -1   # not the TPU pilot's dist_check/
}
follow() {  # follow <slug>: wait until a terminal status; echo it
  local s
  while true; do
    s=$(status "$1")
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) echo "$s"; return 0 ;; esac
    sleep 600
  done
}

# ---- S1 ------------------------------------------------------------------------------------------------------------
PILOT=""
[ -s tmp/chains/nis.pilot ] && PILOT=$(cat tmp/chains/nis.pilot)
while [ -z "$PILOT" ]; do
  s=$(status enveda-exp184-s1-cpu)
  case "$s" in
    *RUNNING*|*COMPLETE*) PILOT=enveda-exp184-s1-cpu ;;
    *)
      r=$(bash scripts/kg_k4.sh kernels push -p "$KD/enveda-exp184-s1-pilot" 2>&1 | tail -1)
      case "$r" in
        *successfully*)
          PILOT=enveda-exp184-s1-pilot; say "GPU pilot pushed on k4 (TPU pilot was: $s)"
          case "$s" in *QUEUED*) bash scripts/kg_k4.sh kernels delete "$K/enveda-exp184-s1-cpu" -y > /dev/null 2>&1 \
                                   && say "queued TPU pilot deleted" ;; esac ;;
        *) case "$s" in *ERROR*|*CANCEL*) say "TPU pilot $s; GPU push refused: $r" ;; esac
           sleep 1800 ;;
      esac ;;
  esac
done
echo "$PILOT" > tmp/chains/nis.pilot
say "following S1 pilot $PILOT"
s=$(follow "$PILOT"); V=$(fetch "$PILOT")
say "S1 $PILOT: $s; verdict ${V:-missing}"
[ -n "$V" ] || { say "S1 has no verdict.json: line stopped (check the log by hand)"; exit 1; }
grep -q '"verdict": "PASS"' "$V" || { say "S1 KILL: $(tr -d '\n' < "$V" | cut -c1-300)"; exit 0; }
say "S1 PASS: $(grep -o '"dev_top1": [0-9.]*\|"dev_mfl_top1": [0-9.]*' "$V" | tr '\n' ' ')"

# ---- S2 ------------------------------------------------------------------------------------------------------------
NIS_PILOT=$PILOT python EXP/EXP002/nis/build_kernels.py > /dev/null || { say "build_kernels failed"; exit 1; }
pushk() {  # pushk <slug>: retry every 30 min (quota / concurrency refusals); restart guard on an existing run
  local r i s
  s=$(status "$1"); case "$s" in *QUEUED*|*RUNNING*|*COMPLETE*) say "$1 already $s"; return 0 ;; esac
  for i in $(seq 1 96); do
    r=$(bash scripts/kg_k4.sh kernels push -p "$KD/$1" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $1"; return 0 ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($1): $r"; sleep 1800
  done
  say "gave up pushing $1"; return 1
}
pushk enveda-exp184-train-s0 || exit 1
pushk enveda-exp184-train-s1 || exit 1
s=$(follow enveda-exp184-train-s0); V=$(fetch enveda-exp184-train-s0)
say "S2 seed 0: $s; $(tr -d '\n' < "${V:-/dev/null}" | grep -o '"dev_top1": [0-9.]*\|"verdict": "[A-Z]*"\|"kills": \[[^]]*\]' | tr '\n' ' ')"
[ -n "$V" ] && grep -q '"verdict": "PASS"' "$V" || { say "S2 seed 0 not PASS: line stopped"; exit 0; }
pushk enveda-exp184-train-s2 || exit 1
for k in 1 2; do
  s=$(follow enveda-exp184-train-s$k); V=$(fetch enveda-exp184-train-s$k)
  say "S2 seed $k: $s; $(tr -d '\n' < "${V:-/dev/null}" | grep -o '"dev_top1": [0-9.]*\|"verdict": "[A-Z]*"' | tr '\n' ' ')"
done
say "S2 done: run the S3 eval kernel by hand (build_kernels.py --line-gpu-hours H, NIS_PILOT=$PILOT)"
