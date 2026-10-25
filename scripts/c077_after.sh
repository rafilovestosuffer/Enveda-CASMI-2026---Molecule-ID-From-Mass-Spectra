#!/usr/bin/env bash
# D-2026-10-25-01: child-077 lock / rank-2 variants (rhrh GPU). Push both (guarded) and smoke-check each against child-060b's
# smoke (dummy test: no molecule is gated, so the lists must equal child-060b's). Writes queue_line.txt only: which variant is
# queued (if any) is decided by F1G / G1G (D-2026-10-24-20) on 26 Oct, by hand. Never queues, never submits. Watchdog-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c077: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
for V in lock r2; do
  KD=EXP/EXP002/kernels/c077_c060b_gen1_${V}; S=enveda-exp002-c077-c060b-gen1-${V}
  if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
    for i in $(seq 1 60); do
      r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
      case "$r" in *successfully*) say "pushed $S (rhrh)"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused ($S): $r"
      sleep 600
    done
  else say "restart guard: $S already pushed"; fi
done
for V in lock r2; do
  S=enveda-exp002-c077-c060b-gen1-${V}
  SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c060b-gluzdov-v18 \
    "RERUN False|C77_GEN1_APPLIED|N1_CHALLENGER_FINAL" "$(cat EXP/EXP002/kernels/c077_c060b_gen1_${V}/message.txt)" \
    && say "$S smoke OK (queue line written, NOT queued)" || say "$S smoke failed"
done
