#!/usr/bin/env bash
# D-2026-10-28-06 / -08: after the weekly GPU reset (~31 Oct; Rafi, rhrh and k4 all refused 28 Oct), push on rhrh
# child-078b-c and the child-076 code-path test (generator forced for every smoke molecule), retrying every 30 min.
# child-078b-c: smoke vs child-064b r3 -> queued. t-c076: C76_GEN_APPLIED with inserted > 0 and no Traceback -> push the
# real child-076 R2, smoke, queued after child-078b-c. Never submits (daily_submit.sh + submit_gate.py do that).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c076c078bc: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
Q=reports/submit_queue.txt
push() {   # push <kernel dir>: retry every 30 min for up to 5 days (quota refusals)
  local KD=$1 r i
  needs_push_dir bash scripts/kg_rhrh.sh "$KD" || { say "restart guard: $KD already pushed"; return 0; }
  for i in $(seq 1 240); do
    r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $KD"; return 0 ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($KD): $r"; sleep 1800
  done
  say "gave up pushing $KD"; return 1
}
queue() {  # queue <slug>
  local QL=reports/val/$1/queue_line.txt ID
  ID=$(cut -d'|' -f1 "$QL")
  grep -q "^$ID|" "$Q" && { say "$ID already queued"; return 0; }
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_$1"; cat "$QL" >> "$Q"; say "queued $1"; cut -d'|' -f1 "$Q" | tee -a "$LOG"
}
B=enveda-exp002-c064b-c3sr3-r2b
S1=enveda-exp002-c078bc-c064b-nrr; ST=enveda-exp002-t-c076-c064b-r2-r3; S2=enveda-exp002-c076-c064b-r2-r3
push EXP/EXP002/kernels/c078bc_c064b_nrr || exit 1
push EXP/EXP002/kernels/t_c076_c064b_r2_r3 || exit 1
if SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rhrhrhrhrh "$S1" "$B" "RERUN False|C3_INSERT_APPLIED|N78_NEURAL_APPLIED" \
     "$(cat EXP/EXP002/kernels/c078bc_c064b_nrr/message.txt)" && ! grep -q "N78_NEURAL_FAILED" reports/val/$S1/*.log; then
  queue "$S1"
else say "$S1 smoke failed: not queued"; fi
SMOKE_WAIT_MIN=420 bash scripts/smoke_check.sh rhrhrhrhrh "$ST" "$B" "RERUN False|C3_INSERT_APPLIED|C76_GEN_APPLIED" "test only" \
  || { say "$ST smoke failed: child-076 not pushed"; exit 1; }
GEN=$(grep -o 'C76_GEN_APPLIED {[^}]*}' reports/val/$ST/*.log | head -1); INS=$(grep -o 'C3_INSERT_APPLIED {[^}]*}' reports/val/$ST/*.log | head -1)
say "t-c076: $GEN | $INS"
echo "$GEN" | grep -q '"with_cands": [1-9]' && echo "$INS" | grep -q '"inserted": [1-9]'   || { say "t-c076 generated or inserted nothing: child-076 not pushed"; exit 1; }
echo "$INS" | grep -q '"from_c76": [1-9]' || { say "t-c076 inserted no child-076 candidates (fallback is not a code-path pass): child-076 not pushed"; exit 1; }
grep -q 'V pool error' reports/val/$ST/*.log && { say "t-c076 worker collector error: child-076 not pushed"; exit 1; }
push EXP/EXP002/kernels/c076_c064b_r2_r3 || exit 1
SMOKE_WAIT_MIN=420 bash scripts/smoke_check.sh rhrhrhrhrh "$S2" "$B" "RERUN False|C3_INSERT_APPLIED|C76_GEN_APPLIED" \
  "exp002 child-076 R2 = child-064b r3 with the gated rank-3 class-3 insert from lab v12's generator (spectral u MS2DeepScore parents, per-parent derive + SWAP) ordered by lab v12's ranker R2; D-2026-10-28-06" \
  || { say "$S2 smoke failed: not queued"; exit 1; }
queue "$S2"
