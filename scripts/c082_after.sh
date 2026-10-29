#!/usr/bin/env bash
# D-2026-10-29-08: after the weekly GPU reset, push child-082 (child-078b-a + PubChem PC_N1 15,000) on rhrh, retrying every
# 30 min (quota refusals, or the 2-session limit while the c076c078bc chain runs), smoke it against child-078b-a and queue
# it. Never submits (daily_submit.sh + submit_gate.py do that).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c082: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
Q=reports/submit_queue.txt
KD=EXP/EXP002/kernels/c082_c078ba_pcn15k; S=enveda-exp002-c082-c078ba-pcn15k; B=enveda-exp002-c078ba-c064b-nrr
if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
  for i in $(seq 1 240); do
    r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $KD"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($KD): $r"; sleep 1800
  done
  case "$r" in *successfully*) ;; *) say "gave up pushing $KD"; exit 1 ;; esac
else say "restart guard: $KD already pushed"; fi
SMOKE_WAIT_MIN=420 bash scripts/smoke_check.sh rhrhrhrhrh "$S" "$B" "RERUN False|C3_INSERT_APPLIED|N78_NEURAL_APPLIED|C82_PC_N1" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
grep -q "N78_NEURAL_FAILED" reports/val/$S/*.log && { say "$S neural stage failed: not queued"; exit 1; }
QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c082"; cat "$QL" >> "$Q"; say "queued $S"
