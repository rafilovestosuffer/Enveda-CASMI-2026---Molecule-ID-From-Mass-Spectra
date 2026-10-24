#!/usr/bin/env bash
# D-2026-10-23-05: child-067 (= child-062b + child-066's SWAP cell) is smoked on Rafi's GPU and queued for 25 Oct only if
# read_1024.json has child-066 AND child-062b each > -0.008 vs child-060b, and the k4 timing run t-c066 passed
# D-2026-10-23-03 (wall <= 8.0 h, no Traceback). Never submits. Launch detached like chains_up.sh.
set -u
cd "$(dirname "$0")/.." || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c067: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
J=reports/val/read_1024.json
for i in $(seq 1 2160); do [ -s "$J" ] && break; sleep 120; done          # up to 72 h
[ -s "$J" ] || { say "no read_1024.json after 72 h"; exit 3; }
G=$(.venv/Scripts/python.exe - "$J" "$LOG" <<'PY'
import json, re, sys
r = json.load(open(sys.argv[1]))
ok = lambda k: isinstance(r.get(k), dict) and r[k].get('delta') is not None and r[k]['delta'] > -0.008
t = [l for l in open(sys.argv[2], encoding='utf-8', errors='replace') if 'k4time: enveda-exp002-t-c066-d2-full-k4:' in l]
m = re.search(r'wall ([0-9.]+) h', t[-1]) if t else None
tok = bool(m) and float(m.group(1)) <= 8.0 and 'traceback False' in t[-1] and 'COMPLETE' in t[-1]
print('GO' if ok('c066') and ok('c062b') and tok else 'NO',
      'c066', r.get('c066'), 'c062b', r.get('c062b'), 'timing', (m.group(1) + ' h') if m else 'missing')
PY
)
say "gate: $G"
case "$G" in GO*) ;; *) say "child-067 not smoked"; exit 0 ;; esac
S=enveda-exp002-c067-c062b-swap-r2b
if needs_push_dir kaggle EXP/EXP002/kernels/c067_c062b_swap_r2b; then   # restart guard (D-2026-10-24-13)
  for i in $(seq 1 30); do
    r=$(kaggle kernels push -p EXP/EXP002/kernels/c067_c062b_swap_r2b 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    say "push refused: $r"; sleep 600
  done
else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/kernels/c067_c062b_swap_r2b already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
SMOKE_WAIT_MIN=220 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|child-066 SWAP ranker r2b:|child-062: zE for|SWAP generator: library|ANALOGUE_PARENTS active=6|N1_CHALLENGER_FINAL" \
  "exp002 child-067 = child-062b (child-060b + r2b PubChem ordering) + child-066's SWAP products ranked by engine 1; D-2026-10-23-05" \
  || { say "c067 smoke failed"; exit 6; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c067"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 8 | tee -a "$LOG"
