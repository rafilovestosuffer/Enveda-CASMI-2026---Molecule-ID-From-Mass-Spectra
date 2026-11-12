#!/usr/bin/env bash
# child-099 after the 14 Nov 2026 00:00 UTC GPU reset (D-2026-11-09-06; HANDOFF 9 Nov 20:25 "To do after 14 Nov").
# Wait for the reset -> push c099 on rafiurrahman01 (retries while both GPU slots are busy) -> wait COMPLETE ->
# download submission.csv + apex_extlib_audit.json -> shape and audit checks -> queue for daily_submit.sh.
# Restart-safe (lib_restart.sh guard). Never submits: daily_submit.sh does that after submit_gate.py.
# The commit log of this notebook family is empty (c098 smoke, 9 Nov), so the checks read the output files, not log markers.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c099: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=.venv/Scripts/python.exe
KD=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-c8d947/EXP/EXP002/kernels/c099_mb45_extlib_band
S=enveda-exp002-c099-mb45-extlib-band; K=rafiurrahman01/$S
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing: $KD"; exit 1; }

until [ "$(date -u +%Y%m%d%H%M)" -ge 202611140002 ]; do sleep 300; done
say "reset time reached"

V=""
if needs_push_dir kaggle "$KD"; then
  for i in $(seq 1 48); do   # up to 12 h: other projects' gpu.cmd runs can hold both GPU slots right after the reset
    r=$(timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v 'outdated' | tail -1)
    case "$r" in *successfully*) V=$(echo "$r" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); say "pushed v$V: $r"; break ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($i): $r"
    sleep 900
  done
  [ -n "$V" ] || { say "push failed after 12 h: stop"; exit 2; }
else
  say "restart guard: $K already pushed"
fi

s=""
for i in $(seq 1 600); do   # up to 10 h (fast commit run is short; the queue can be long)
  s=$(timeout 120 kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; exit 3 ;; esac
  sleep 60
done
case "$s" in *COMPLETE*) ;; *) say "$K not complete: $s"; exit 3 ;; esac
[ -n "$V" ] || V=1   # restart after a successful push: c099 had never been pushed before 14 Nov, so its first version is 1

D=reports/val/$S; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|^apex_extlib_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && [ -s "$D/apex_extlib_audit.json" ] && break
  sleep 120
done
[ -s "$D/submission.csv" ] && [ -s "$D/apex_extlib_audit.json" ] || { say "$K missing submission.csv or audit json: NOT queued"; exit 4; }

chk=$($PY - "$D" <<'EOF'
import json, sys, pandas as pd
d = sys.argv[1]
a = json.load(open(f'{d}/apex_extlib_audit.json'))
s = pd.read_csv(f'{d}/submission.csv')
n = s['smiles'].astype(str).str.split(';').map(len)
bad = []
if a.get('molecules') != 400: bad.append(f"audit molecules {a.get('molecules')}")
if a.get('band_lo') != 0.7: bad.append(f"band_lo {a.get('band_lo')}")
if len(s) != 400 or s.iloc[:, 0].nunique() != 400: bad.append(f'rows {len(s)}')
if n.min() < 1 or n.max() > 25: bad.append(f'candidates {n.min()}..{n.max()}')
print('OK ' + json.dumps(a) if not bad else 'BAD ' + '; '.join(bad))
EOF
)
say "$K checks: $chk"
case "$chk" in OK*) ;; *) say "$K NOT queued"; exit 5 ;; esac

Q=reports/submit_queue.txt
grep -q "^$K|" "$Q" 2>/dev/null && { say "$K already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c099" 2>/dev/null
echo "$K|$V|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
say "queued $K v$V"
