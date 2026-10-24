#!/usr/bin/env bash
# D-2026-10-24-03: child-070 (child-060b + test-set networking insert at rank 2 for class-3-gated molecules).
# (1) from 2026-10-24T03:00Z (after the 24 Oct children took Rafi's GPU) push it on Rafi's GPU and smoke-check it
#     (code path only: the dummy test has no network edges);
# (2) after read_1025.json (lean-NET's public reading): append its line to the queue only if lean-NET >= 1.5
#     molecule-equivalents, or 0.5-1.5 with the relative-hidden lab's realistic gain >= +3 points. Never submits.
# Launch detached like chains_up.sh; relaunch after a reboot if no "c070:" gate line exists yet (check `kernels status`
# before re-pushing).
set -u
cd "$(dirname "$0")/.." || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c070: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
target=$(date -u -d "2026-10-24T03:00:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
S=enveda-exp002-c070-c060b-net-r2
if needs_push_dir kaggle EXP/EXP002/kernels/c070_c060b_net_r2; then   # restart guard (D-2026-10-24-13)
  for i in $(seq 1 60); do
    r=$(kaggle kernels push -p EXP/EXP002/kernels/c070_c060b_net_r2 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $r"
    sleep 600
  done
else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/kernels/c070_c060b_net_r2 already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|lean-NET r2b ranker:|NET_APPLIED|C070_INSERT|N1_CHALLENGER_FINAL" \
  "exp002 child-070 = child-060b + test-set networking: top network-derived candidate at rank 2 for class-3-gated molecules; D-2026-10-24-03" \
  || { say "c070 smoke failed"; exit 6; }
J=reports/val/read_1025.json
for i in $(seq 1 2160); do [ -s "$J" ] && break; sleep 120; done
[ -s "$J" ] || { say "no read_1025.json after 72 h"; exit 3; }
G=$(.venv/Scripts/python.exe - "$J" <<'PY'
import json, os, sys
r = json.load(open(sys.argv[1]))
ln = r.get('lean_net') if isinstance(r.get('lean_net'), dict) else None
lab = None
p = 'reports/val/netlab/dfp_out/netlab.json'
if os.path.exists(p):
    lab = json.load(open(p)).get('summary', {}).get('gain_REAL')
m = ln.get('m') if ln else None
go = m is not None and (m >= 1.5 or (m >= 0.5 and lab is not None and lab >= 0.03))
print('GO' if go else 'NO', 'lean_net', m, 'lab_gain_REAL', lab)
PY
)
say "gate: $G"
case "$G" in GO*) ;; *) say "child-070 not queued"; exit 0 ;; esac
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c070"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 10 | tee -a "$LOG"
