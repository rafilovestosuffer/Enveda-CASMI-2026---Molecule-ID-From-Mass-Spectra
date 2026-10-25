#!/usr/bin/env bash
# D-2026-10-25-04 (expA176 own-NRR): push nrr-prep (rhrh CPU), wait; push nrr-train (rhrh GPU), wait; fetch the variants'
# checkpoints / histories; run the offline evaluation (H, N) for each variant locally. Never queues, never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) nrr: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
R() { bash scripts/kg_rhrh.sh "$@"; }
wait_done() {   # <slug> <max minutes>
  for i in $(seq 1 "$2"); do
    s=$(R kernels status "rhrhrhrhrh/$1" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) return 0 ;; *ERROR*|*CANCEL*) say "$1 FAILED: $s"; return 1 ;; esac
    sleep 60
  done; say "$1 not complete after $2 min"; return 1
}
for K in prep train; do
  KD=EXP/EXP002/nrr/kernels/enveda-exp002-nrr-$K; S=enveda-exp002-nrr-$K
  if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
    for i in $(seq 1 60); do
      r=$(R kernels push -p "$KD" 2>&1 | tail -1)
      case "$r" in *successfully*) say "pushed $S"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused ($S): $r"; sleep 600
    done
  else say "restart guard: $S already pushed"; fi
  wait_done "$S" 720 || exit 1
done
D=reports/val/nrr/train; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 R kernels output rhrhrhrhrh/enveda-exp002-nrr-train -p "$D" -o \
    --file-pattern '(best_validation_model[.]pt|training_history[.]json|config[.]json|nrr_train_result[.]json|[.]log)$' >/dev/null 2>&1
  [ -s "$D/nrr_train_result.json" ] && break; sleep 120
done
[ -s "$D/nrr_train_result.json" ] || { say "train outputs missing"; exit 1; }
say "train result: $(tr -d '\n ' < "$D/nrr_train_result.json")"
for V in E16 ELONG; do
  [ -s "$D/$V/best_validation_model.pt" ] || { say "$V checkpoint missing"; continue; }
  python EXP/EXP002/nrr/eval_nrr.py --bundle EXP/EXP002/nrr/sanpier_src --ckpt "$D/$V/best_validation_model.pt" --tag "own_$V" \
    > "reports/val/nrr/eval_own_$V.log" 2>&1 && say "eval own_$V written" || say "eval own_$V FAILED"
done
