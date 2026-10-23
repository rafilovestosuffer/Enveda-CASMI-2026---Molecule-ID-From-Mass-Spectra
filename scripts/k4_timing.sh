#!/usr/bin/env bash
# D-2026-10-23-03: k4 (shahedtheboss) full-size timing runs of the 24 Oct children (built by
# EXP/EXP002/children/k4_timing/build.py): child-066 with D2 standing in for r2b, then child-063b r3 (runtime proxy for
# child-064b r3 / child-065). Pushes each when a k4 GPU slot is free, waits, fetches log + csv, writes the runtime.
# Never queues, never submits. Launch detached like chains_up.sh; never two copies.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) k4time: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
push() {   # dir
  for i in $(seq 1 90); do
    o=$(bash scripts/kg_k4.sh kernels push -p "$1" 2>&1 | tail -1)
    case "$o" in *successfully*) say "pushed $1"; return 0 ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($1): $o"
    sleep 600
  done
  return 1
}
read_one() {   # slug
  K=shahedtheboss/$1; D=reports/val/k4-timing/$1; mkdir -p "$D"
  for i in $(seq 1 720); do
    s=$(bash scripts/kg_k4.sh kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
    sleep 120
  done
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 bash scripts/kg_k4.sh kernels output "$K" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  r=$(.venv/Scripts/python.exe - "$L" <<'PY'
import json, re, sys
p = sys.argv[1] if len(sys.argv) > 1 else ''
try:
    rows = json.loads(open(p, encoding='utf-8').read())
except Exception as e:
    print('log unreadable', repr(e)[:80]); sys.exit(0)
t = max((r.get('time', 0) for r in rows), default=0)
txt = ''.join(r.get('data', '') for r in rows)
rec = re.findall(r'V43_EXECUTION_RECEIPT (\{.*?\})', txt)
tb = 'Traceback' in txt
print(f'wall {t / 3600:.2f} h ({t:.0f} s); receipt {rec[-1] if rec else "none"}; traceback {tb}')
PY
)
  say "$1: $s | $r"
}
push tmp/k4_t_c066_d2_full || { say "t-c066 never pushed"; exit 2; }
push tmp/k4_t_c063b_r3_full || say "t-c063b never pushed"
read_one enveda-exp002-t-c066-d2-full-k4
read_one enveda-exp002-t-c063b-r3-full-k4
