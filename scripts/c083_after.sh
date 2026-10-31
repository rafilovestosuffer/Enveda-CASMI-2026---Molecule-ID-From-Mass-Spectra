#!/usr/bin/env bash
# D-2026-10-31-04: after the weekly GPU reset, push child-083 (unchanged attributed fork of busyaprime m1, the public 0.477
# recipe) on rafiurrahman01, retrying every 30 min (quota refusals), smoke it and queue it. Never submits
# (daily_submit.sh + submit_gate.py do that).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c083: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
Q=reports/submit_queue.txt
KD=EXP/EXP002/kernels/c083_pub477_m1; S=enveda-exp002-c083-pub477-m1; B=enveda-exp002-c078ba-c064b-nrr
if needs_push_dir kaggle "$KD"; then
  for i in $(seq 1 240); do
    r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $KD"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($KD): $r"; sleep 1800
  done
  case "$r" in *successfully*) ;; *) say "gave up pushing $KD"; exit 1 ;; esac
else say "restart guard: $KD already pushed"; fi
SMOKE_WAIT_MIN=420 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$B" "Exact V2 control|SUBMISSION READY|MERGE" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
L=reports/val/$S/$S.log; [ -s "$L" ] || L=$(ls reports/val/$S/*.log | head -1)   # 31 Oct: not bootstrap.log
grep -o 'MERGE.\{0,40\}' "$L" | grep -q 'applied' || { say "$S merge cell not applied: not queued"; exit 1; }
grep -q 'restored_custom_after_error\|physical_overlay_failed' "$L" && { say "$S fragment check or merge failed: not queued"; exit 1; }
QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c083"; cat "$QL" >> "$Q"; say "queued $S"
