#!/usr/bin/env bash
# D-2026-10-24-29: lean probes V0 (lab v12 generator, r2b order) / V2 (same candidates, lab v12 ranker), Rafi CPU. Push both
# (guarded), smoke-check both against the lean-ALLRM smoke, queue BOTH at the end of the queue or neither (paired probes).
# Never submits. Supervisor-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) v12: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
for T in v0 v2; do
  KD=EXP/EXP002/kernels/probe_lean_$T
  if needs_push_dir kaggle "$KD"; then
    for i in $(seq 1 60); do
      r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
      case "$r" in *successfully*) say "pushed probe_lean_$T"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused (probe_lean_$T): $r"
      sleep 600
    done
  else say "restart guard: probe_lean_$T already pushed"; fi
done
ok=1
for T in v0 v2; do
  S=enveda-exp002-probe-lean-$T
  SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-probe-lean-allrm \
    "RERUN False|V r2b ranker:|aligned embedding|LEAN_PROBE_APPLIED" "$(cat EXP/EXP002/kernels/probe_lean_$T/message.txt)" \
    || { say "$S smoke failed"; ok=0; }
done
[ "$ok" = 1 ] || { say "a smoke failed: neither probe queued (paired)"; exit 6; }
Q=reports/submit_queue.txt
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_v12"
for T in v0 v2; do
  QL=reports/val/enveda-exp002-probe-lean-$T/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
  grep -q "^$ID|" "$Q" && { say "$ID already queued"; continue; }
  cat "$QL" >> "$Q"; say "queued enveda-exp002-probe-lean-$T (end of queue)"
done
cut -d'|' -f1 "$Q" | tee -a "$LOG"
