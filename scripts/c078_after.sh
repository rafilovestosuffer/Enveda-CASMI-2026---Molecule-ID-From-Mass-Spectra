#!/usr/bin/env bash
# D-2026-10-25-03: child-078 (child-064b r3 + sanpier's fixed neural rerank). Push on rafiurrahman01 (guarded), smoke-check
# against child-064b r3's smoke, then put its queue line BEFORE lean-V0 (27 Oct: ALLR, ALLRM, c078 [, c077 by hand]; V0 / V2
# move to 28 Oct). Never submits. Watchdog-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c078: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
KD=EXP/EXP002/kernels/c078_c064b_nrr015; S=enveda-exp002-c078-c064b-nrr015
if needs_push_dir kaggle "$KD"; then
  for i in $(seq 1 60); do
    r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($S): $r"
    sleep 600
  done
else say "restart guard: $S already pushed"; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c064b-c3sr3-r2b \
  "RERUN False|C3_INSERT_APPLIED|N78_NEURAL_APPLIED" "$(cat $KD/message.txt)" || { say "$S smoke failed"; exit 1; }
grep -q "N78_NEURAL_FAILED" reports/val/$S/*.log && { say "$S neural cell FAILED in smoke"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c078"
if grep -q "^enveda-exp002-probe-lean-v0|" "$Q"; then
  awk -v L="$(cat "$QL")" '/^enveda-exp002-probe-lean-v0\|/ && !d {print L; d=1} {print}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
else cat "$QL" >> "$Q"; fi
say "queued $S before lean-V0"
cut -d'|' -f1 "$Q" | tee -a "$LOG"
