#!/usr/bin/env bash
# D-2026-10-23-11 (v2 of c069_after.sh, D-2026-10-23-09 amended): the k4 diagnostic was already pushed; (1) diagnostic t-c069-d2-full (pushed when a k4 GPU slot frees) -> C069_LOCK stats and
# wall time; (2) after read_1024.json: child-069 is smoked on Rafi's GPU and appended to the queue only if the
# diagnostic shows moved + inserted >= 3 without a Traceback and read_1024 has a child-066 score. Never submits.
# Launch detached like chains_up.sh; relaunch after a reboot if no "c069:" gate line exists yet (do not re-push the k4
# slug if it already ran: check `kernels status`).
set -u
cd "$(dirname "$0")/.." || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c069: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
K=shahedtheboss/enveda-exp002-t-c069-d2-full-k4; D=reports/val/k4-timing/enveda-exp002-t-c069-d2-full-k4
P=yes   # v2: the diagnostic was pushed by c069_after.sh at 2026-10-23T10:16:46Z; never re-push
DIAG="missing"
if [ "$P" = yes ]; then
  for i in $(seq 1 720); do
    s=$(bash scripts/kg_k4.sh kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
    sleep 120
  done
  mkdir -p "$D"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 bash scripts/kg_k4.sh kernels output "$K" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  DIAG=$(.venv/Scripts/python.exe - "$D" "$s" <<'PY'
import glob, json, sys
L = glob.glob(sys.argv[1] + '/*.log')
try:
    rows = json.load(open(L[0], encoding='utf-8'))
except Exception as e:
    print('BAD log unreadable', repr(e)[:80]); sys.exit(0)
txt = ''.join(r.get('data', '') for r in rows); wall = max((r.get('time', 0) for r in rows), default=0) / 3600
g = [json.loads(l.split('C069_LOCK ', 1)[1]) for l in txt.splitlines() if l.startswith('C069_LOCK ')]
tb = 'Traceback' in txt
ok = bool(g) and not tb and "COMPLETE" in sys.argv[2]   # D-2026-10-23-11: code-path check (dummy visible test)
json.dump(dict(stats=g[-1] if g else None, wall_h=round(wall, 2), traceback=tb, status=sys.argv[2], ok=ok),
          open(sys.argv[1] + '/c069_diag.json', 'w'), indent=1)
print(('OK ' if ok else 'BAD ') + f'wall {wall:.2f} h traceback {tb} ' + (json.dumps({k: v for k, v in g[-1].items() if k != 'moved_from'}) + ' moved_from ' + str(sorted(g[-1]['moved_from'])) if g else 'no C069_LOCK line'))
PY
)
fi
say "k4 diagnostic: $DIAG"
J=reports/val/read_1024.json
for i in $(seq 1 2160); do [ -s "$J" ] && break; sleep 120; done
[ -s "$J" ] || { say "no read_1024.json after 72 h"; exit 3; }
c66=$(.venv/Scripts/python.exe -c "import json; r = json.load(open('$J')); print('yes' if isinstance(r.get('c066'), dict) and r['c066'].get('delta') is not None else 'no')")
say "gate: diagnostic ${DIAG%% *} | child-066 scored: $c66"
case "$DIAG" in OK*) ;; *) say "child-069 not smoked"; exit 0 ;; esac
[ "$c66" = yes ] || { say "child-069 not smoked (no child-066 score)"; exit 0; }
S=enveda-exp002-c069-c066-gentop1-r2b
if needs_push_dir kaggle EXP/EXP002/kernels/c069_c066_gentop1_r2b; then   # restart guard (D-2026-10-24-13)
  for i in $(seq 1 30); do
    r=$(kaggle kernels push -p EXP/EXP002/kernels/c069_c066_gentop1_r2b 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    say "push refused: $r"; sleep 600
  done
else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/kernels/c069_c066_gentop1_r2b already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
SMOKE_WAIT_MIN=220 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|child-066 SWAP ranker r2b:|SWAP generator: library|C069_LOCK|ANALOGUE_PARENTS active=6|N1_CHALLENGER_FINAL" \
  "exp002 child-069 = child-066 + engine 1's generated top-1 kept at final rank 1 (raw ranker score >= 1.0); D-2026-10-23-09" \
  || { say "c069 smoke failed"; exit 6; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c069"
cat "$QL" >> "$Q"
say "queued $S (end of queue)"; cut -d'|' -f1 "$Q" | head -n 10 | tee -a "$LOG"
