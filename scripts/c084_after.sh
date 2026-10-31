#!/usr/bin/env bash
# D-2026-10-31-07: push child-084 (child-083 + PC_N1 15,000 in m1's embedded pipeline) on rafiurrahman01 and its full-size
# timing dry run on rafiurrahman01 (D-2026-10-31-08; KAGGLE_IS_COMPETITION_RERUN forced, never submitted), retrying every 30 min (quota / session
# refusals). Smoke child-084 vs child-083; then wait for the k4 run, apply the timing gate (scripts/c084_timing.py) and
# queue child-084 only if both pass. Never submits (daily_submit.sh + submit_gate.py do that).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c084: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
Q=reports/submit_queue.txt
KD=EXP/EXP002/kernels/c084_m1_pcn15k; S=enveda-exp002-c084-m1-pcn15k; B=enveda-exp002-c083-pub477-m1
KD4=EXP/EXP002/kernels/c084_m1_pcn15k_full; S4=enveda-exp002-c084-m1-pcn15k-full   # D-2026-10-31-08: on rafiurrahman01, not k4
push() {   # push <dir> <cli words...>
  local d=$1 r i; shift
  needs_push_dir "$@" "$d" || { say "restart guard: $d already pushed"; return 0; }
  for i in $(seq 1 96); do
    r=$("$@" kernels push -p "$d" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $d"; return 0 ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($d): $r"; sleep 1800
  done
  say "gave up pushing $d"; return 1
}
push "$KD" kaggle || exit 1
push "$KD4" kaggle || exit 1
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" "$B" "Exact V2 control|SUBMISSION READY|MERGE" \
  "$(cat $KD/message.txt)" || { say "$S smoke failed: not queued"; exit 1; }
grep -q 'PUBCHEM CHANNEL FAILED' reports/val/$S/*.log && { say "$S PubChem channel fell back: not queued"; exit 1; }
grep -o 'MERGE.\{0,40\}' reports/val/$S/$S.log | grep -q 'applied' || { say "$S merge cell not applied: not queued"; exit 1; }
SMOKE_WAIT_MIN=660 bash scripts/smoke_check.sh rafiurrahman01 "$S4" "$B" "C84_FULL|SUBMISSION READY|MERGE" "dry run, never submitted" \
  || { say "$S4 timing run failed: child-084 not queued"; exit 1; }
PYTHONUTF8=1 kaggle kernels output "rafiurrahman01/$S4" -p "reports/val/$S4" --file-pattern 'submission_pipeline[.]log$' -o > /dev/null 2>&1
.venv/Scripts/python.exe scripts/c084_timing.py "reports/val/$S4" | tee -a "$LOG" | grep -q 'C84 TIMING GATE PASS' \
  || { say "timing gate FAIL: child-084 not queued (D-2026-10-31-07)"; exit 1; }
QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c084"; cat "$QL" >> "$Q"; say "queued $S"
