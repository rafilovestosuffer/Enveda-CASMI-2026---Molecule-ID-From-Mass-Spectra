#!/usr/bin/env bash
# child-108 chain (D-2026-11-21-02, 21 Nov 2026): child-106 with SPEC_W 0.12 -> 0.0 (NIST-depositor flag unused).
# Pushes rafiurrahman01/enveda-exp002-c108-specw0 when an account-1 GPU slot is free. lib_restart.sh's guard is checked
# before EVERY attempt, so a re-run or a push that timed out but went through never creates a second version. Then it
# waits for COMPLETE, downloads submission.csv + logs, runs the mechanical check against child-106's visible-test lists
# (rebuilt from the rank-map probe outputs: R1 + R2 + R3P ranks 3-25) and queues it for scripts/daily_submit.sh.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c108: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b
PR=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488/reports/val/probes_c106
KD=$WT/EXP/EXP002/kernels/enveda-exp002-c108-specw0
K=rafiurrahman01/enveda-exp002-c108-specw0
Q=reports/submit_queue.txt
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
if grep -q "^$K|" "$Q" 2>/dev/null || grep -q "SUBMITTED $K " reports/daily_submit.log 2>/dev/null; then
  say "already queued or submitted"; exit 0
fi
for i in $(seq 1 288); do   # up to 48 h, one attempt per 10 min
  needs_push_dir kaggle "$KD" || break
  r=$(timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v "^Warning: Looks like you" | tail -1)
  case "$r" in
    *"successfully pushed"*) say "pushed: $r"; break ;;
    *) say "push refused ($i): $r"; sleep 600 ;;
  esac
done
if needs_push_dir kaggle "$KD"; then say "never started within 48 h"; exit 2; fi
VER=$($PY scripts/kernel_version.py "$K" 2>/dev/null | grep -v "^Warning" | awk -F'\t' '{print $2}' | grep -E '^[0-9]+$' | tail -1)
[ -n "$VER" ] || VER=$(grep "c108: pushed:" "$LOG" | tail -1 | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1)
[ -n "$VER" ] || VER=1
s=""
for i in $(seq 1 300); do   # up to 10 h
  s=$(timeout 120 kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "status v$VER: $s"
case "$s" in *COMPLETE*) ;; *) say "not complete: NOT queued"; exit 3 ;; esac
D=$WT/reports/val/c108; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|^p5tail_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && break
  sleep 120
done
chk=$(PYTHONIOENCODING=utf-8 $PY - "$D" "$PR" <<'EOF'
import json, sys
import pandas as pd
d, pr = sys.argv[1], sys.argv[2]
bad, info = [], {}
try:
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    s = rd(f'{d}/submission.csv')
    r1, r2, r3 = rd(f'{pr}/r1/submission.csv'), rd(f'{pr}/r2/submission.csv'), rd(f'{pr}/r3p/submission.csv')
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != r1.molecule_id.tolist(): bad.append('molecule order differs from child-106')
    L = s.smiles.str.split(';')
    if L.map(len).min() < 1 or L.map(len).max() > 25: bad.append('list length')
    c106 = [[a.split(';')[0], b.split(';')[0]] + c.split(';')[2:] for a, b, c in zip(r1.smiles, r2.smiles, r3.smiles)]
    same1 = sum(x[0] == y[0] for x, y in zip(L, c106)) / len(s)
    sameset = sum(set(x) == set(y) for x, y in zip(L, c106)) / len(s)
    sameorder = sum(list(x) == list(y) for x, y in zip(L, c106)) / len(s)
    info = dict(rank1_same=round(same1, 4), set_same=round(sameset, 4), order_same=round(sameorder, 4))
    if same1 < 0.97: bad.append(f'rank-1 equal to child-106 only {same1:.3f}')
    if sameset < 0.97: bad.append(f'candidate set equal only {sameset:.3f}')
except Exception as e:
    bad.append(repr(e)[:200])
json.dump(info, open(f'{d}/c108_check.json', 'w'))
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' ') + json.dumps(info))
EOF
)
say "checks: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; exit 4 ;; esac
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c108" 2>/dev/null
echo "$K|$VER|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
say "queued $K v$VER"
