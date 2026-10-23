#!/usr/bin/env bash
# D-2026-10-23-08: (1) k4 dry run of child-068 with the gate forced open (D2 stand-in), pushed when a k4 GPU slot frees,
# checked for C068_GATE gated = molecules and rerun_failed = 0; (2) after read_1024.json: child-068 is smoked on Rafi's
# GPU and appended to the queue only if child-066 < +0.008 vs child-060b, the forced dry run passed and the t-c066
# timing run W <= 7.5 h. Never submits. Launch detached like chains_up.sh; relaunch after a reboot if no "c068:" gate
# line exists yet (do not re-push a k4 slug that already ran: check `kernels status`).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c068: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
DRY=fail
for i in $(seq 1 120); do
  o=$(bash scripts/kg_k4.sh kernels push -p tmp/k4_c068_forced 2>&1 | tail -1)
  case "$o" in *successfully*) say "pushed k4 forced dry run"; DRY=pushed; break ;; esac
  [ $((i % 6)) = 1 ] && say "k4 push refused: $o"
  sleep 600
done
if [ "$DRY" = pushed ]; then
  if SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh shahedtheboss enveda-exp002-c068-forced-k4 enveda-exp002-c060b-k4 \
       "RERUN False|child-068 gated SWAP|C068_GATE|SWAP generator: library|N1_CHALLENGER_FINAL" "k4 forced dry run of child-068"; then
    G=$(.venv/Scripts/python.exe - reports/val/enveda-exp002-c068-forced-k4 <<'PY'
import glob, json, sys
L = glob.glob(sys.argv[1] + '/*.log')
txt = ''.join(r.get('data', '') for r in json.load(open(L[0], encoding='utf-8'))) if L else ''
g = [json.loads(l.split('C068_GATE ', 1)[1]) for l in txt.splitlines() if l.startswith('C068_GATE ')]
ok = bool(g) and g[-1]['molecules'] > 0 and g[-1]['gated'] == g[-1]['molecules'] and g[-1]['rerun_failed'] == 0
print(('OK ' if ok else 'BAD ') + (json.dumps(g[-1]) if g else 'no C068_GATE line'))
PY
)
    case "$G" in OK*) DRY=ok ;; *) DRY=fail ;; esac
    say "forced dry run: $G -> $DRY"
  else
    DRY=fail; say "forced dry run smoke failed"
  fi
fi
J=reports/val/read_1024.json
for i in $(seq 1 2160); do [ -s "$J" ] && break; sleep 120; done
[ -s "$J" ] || { say "no read_1024.json after 72 h"; exit 3; }
GO=$(.venv/Scripts/python.exe - "$J" "$LOG" "$DRY" <<'PY'
import json, re, sys
r = json.load(open(sys.argv[1])); dry = sys.argv[3]
c66 = r.get('c066') if isinstance(r.get('c066'), dict) else None
t = [l for l in open(sys.argv[2], encoding='utf-8', errors='replace') if 'k4time: enveda-exp002-t-c066-d2-full-k4:' in l]
m = re.search(r'wall ([0-9.]+) h', t[-1]) if t else None
tok = bool(m) and float(m.group(1)) <= 7.5 and 'traceback False' in t[-1] and 'COMPLETE' in t[-1]
go = c66 is not None and c66.get('delta') is not None and c66['delta'] < 0.008 and dry == 'ok' and tok
print('GO' if go else 'NO', 'c066', c66, 'dry', dry, 'timing', (m.group(1) + ' h') if m else 'missing')
PY
)
say "gate: $GO"
case "$GO" in GO*) ;; *) say "child-068 not smoked"; exit 0 ;; esac
S=enveda-exp002-c068-c060b-swapg-r2b
for i in $(seq 1 30); do
  r=$(kaggle kernels push -p EXP/EXP002/kernels/c068_c060b_swapg_r2b 2>&1 | tail -1)
  case "$r" in *successfully*) say "pushed $S"; break ;; esac
  say "push refused: $r"; sleep 600
done
SMOKE_WAIT_MIN=220 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|child-066 SWAP ranker r2b:|child-068 gated SWAP|C068_GATE|SWAP generator: library|ANALOGUE_PARENTS active=6|N1_CHALLENGER_FINAL" \
  "exp002 child-068 = child-066 with SWAP products only for molecules the class-3 gate flags (two-pass engine 1); D-2026-10-23-08" \
  || { say "c068 smoke failed"; exit 6; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c068"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 10 | tee -a "$LOG"
