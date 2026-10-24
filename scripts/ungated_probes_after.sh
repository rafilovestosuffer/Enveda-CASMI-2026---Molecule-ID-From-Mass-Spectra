#!/usr/bin/env bash
# D-2026-10-24-23: probes F1UD / G1UD (rhrh GPU). Push both (guarded), smoke-check each against child-060b's smoke, then append
# their queue lines at the end of the queue (after the 25 Oct lines; they are 27 Oct probes). Never submits. Watchdog-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) ungatedprobes: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
for T in f1ud g1ud; do
  KD=EXP/EXP002/kernels/probe_${T}_c060b; S=enveda-exp002-probe-${T}-c060b
  if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
    for i in $(seq 1 60); do
      r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
      case "$r" in *successfully*) say "pushed $S (rhrh)"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused ($S): $r"
      sleep 600
    done
  else say "restart guard: $S already pushed"; fi
done
for T in f1ud g1ud; do
  S=enveda-exp002-probe-${T}-c060b; U=$(echo $T | tr a-z A-Z)
  SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c060b-gluzdov-v18 \
    "RERUN False|PROBE_${U}_APPLIED|N1_CHALLENGER_FINAL" "$(cat EXP/EXP002/kernels/probe_${T}_c060b/message.txt)" \
    || { say "$S smoke failed"; continue; }
  Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
  ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; continue; }
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_$T"
  cat "$QL" >> "$Q"; say "queued $S (end of queue)"
done
cut -d'|' -f1 reports/submit_queue.txt | tee -a "$LOG"
