#!/usr/bin/env bash
# D-2026-10-26-07: probe SWAP12 on rhrh: push (guarded), smoke vs child-064b r3, append to the queue (28 Oct). Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) swap12: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
KD=EXP/EXP002/kernels/probe_swap12_c064b; S=enveda-exp002-probe-swap12-c064b
if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
  for i in $(seq 1 60); do
    r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S (rhrh)"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($S): $r"; sleep 600
  done
else say "restart guard: $S already pushed"; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c064b-c3sr3-r2b \
  "RERUN False|C3_INSERT_APPLIED|PROBE_SWAP12_APPLIED" "$(cat $KD/message.txt)" || { say "$S smoke failed"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_swap12"; cat "$QL" >> "$Q"; say "queued $S (end of queue)"
cut -d'|' -f1 "$Q" | tee -a "$LOG"
