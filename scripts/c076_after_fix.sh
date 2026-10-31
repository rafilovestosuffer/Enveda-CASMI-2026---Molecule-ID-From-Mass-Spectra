#!/usr/bin/env bash
# 31 Oct: the second half of scripts/c076_c078bc_after.sh, re-armed after the ms2ds glob fix (t-c076 v1 / v2 ERROR:
# the rhrh dataset enveda-ms2ds-plain holds encoder_plain.pt at its root, so '**/ms2ds_plain/encoder_plain.pt' found
# nothing; the glob is now '**/encoder_plain.pt'). child-078b-c is already submitted (07:40 UTC) and is not touched.
# Rule D-2026-10-28-06 unchanged. 31 Oct 10:30 UTC: both kernels moved back to rafiurrahman01 with their original metadata
# (kernel source rafiurrahman01/enveda-exp002-ms2ds-export holds all five ms2ds_plain files; the rhrh dataset lacks rep_*.npy).
# Rule D-2026-10-28-06 unchanged. Never submits (daily_submit.sh + submit_gate.py do that).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c076fix: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
Q=reports/submit_queue.txt
push() {   # push <kernel dir>: retry every 30 min for up to 2 days (quota / session refusals)
  local KD=$1 r i
  needs_push_dir kaggle "$KD" || { say "restart guard: $KD already pushed"; return 0; }
  for i in $(seq 1 96); do
    r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $KD"; return 0 ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($KD): $r"; sleep 1800
  done
  say "gave up pushing $KD"; return 1
}
B=enveda-exp002-c064b-c3sr3-r2b
ST=enveda-exp002-t-c076-c064b-r2-r3; S2=enveda-exp002-c076-c064b-r2-r3
push EXP/EXP002/kernels/t_c076_c064b_r2_r3 || exit 1
SMOKE_WAIT_MIN=420 bash scripts/smoke_check.sh rafiurrahman01 "$ST" "$B" "RERUN False|C3_INSERT_APPLIED|C76_GEN_APPLIED" "test only" \
  || { say "$ST smoke failed: child-076 not pushed"; exit 1; }
GEN=$(grep -o 'C76_GEN_APPLIED {[^}]*}' reports/val/$ST/$ST.log | head -1); INS=$(grep -o 'C3_INSERT_APPLIED {[^}]*}' reports/val/$ST/$ST.log | head -1)
say "t-c076: $GEN | $INS"
echo "$GEN" | grep -qE '"with_cands[\]?": [1-9]' && echo "$INS" | grep -qE '"inserted[\]?": [1-9]'   || { say "t-c076 generated or inserted nothing: child-076 not pushed"; exit 1; }
echo "$INS" | grep -qE '"from_c76[\]?": [1-9]' || { say "t-c076 inserted no child-076 candidates (fallback is not a code-path pass): child-076 not pushed"; exit 1; }
grep -q 'V pool error' reports/val/$ST/$ST.log && { say "t-c076 worker collector error: child-076 not pushed"; exit 1; }
push EXP/EXP002/kernels/c076_c064b_r2_r3 || exit 1
SMOKE_WAIT_MIN=420 bash scripts/smoke_check.sh rafiurrahman01 "$S2" "$B" "RERUN False|C3_INSERT_APPLIED|C76_GEN_APPLIED" \
  "exp002 child-076 R2 = child-064b r3 with the gated rank-3 class-3 insert from lab v12's generator (spectral u MS2DeepScore parents, per-parent derive + SWAP) ordered by lab v12's ranker R2; D-2026-10-28-06" \
  || { say "$S2 smoke failed: not queued"; exit 1; }
QL=reports/val/$S2/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c076"; cat "$QL" >> "$Q"; say "queued $S2"
