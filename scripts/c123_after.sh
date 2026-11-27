#!/usr/bin/env bash
# D-2026-11-27-01 executor (27 Nov 2026): waits for child-122's public score, applies the pre-registered reading, and on a
# pass (child-122 >= 0.513, i.e. >= 0.509 + 0.004) pushes child-123 (= child-116 + the same MetFrag tier term, account 1)
# once the 28 Nov 00:00 UTC GPU reset has passed, then runs the g2m commit chain that queues it for daily_submit.
# Neutral or fail -> logs the reading and exits. Never submits.
# usage: bash c123_after.sh   (run from anywhere; the reading is logged to reports/post_reset_push.log and reports/val/c122/reading.txt)
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84
RW=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/research-score-improvement-915e07
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
SLUG=enveda-exp002-c123-v509mf-genmf
KD=$WT/EXP/EXP002/kernels/$SLUG
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c123after: $*" | tee -a "$LOG"; }

score=""
for i in $(seq 1 120); do   # up to 20 h (the 0.509 notebook's scoring rerun takes ~6 h)
  score=$(timeout 180 kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | PYTHONIOENCODING=utf-8 $PY -c "
import sys, csv, io
lines = sys.stdin.read().splitlines()
k = next((i for i, l in enumerate(lines) if l.startswith('ref,')), None)
if k is None: sys.exit()
for r in csv.DictReader(io.StringIO('\n'.join(lines[k:]))):
    if r.get('description', '').startswith('exp002 child-122 = '):
        st = r.get('status', ''); ps = r.get('publicScore', '')
        if 'COMPLETE' in st and ps not in ('', 'None'): print(ps)
        elif 'ERROR' in st: print('ERROR')
        break
")
  [ -n "$score" ] && break
  [ $((i % 6)) -eq 1 ] && say "waiting for the child-122 score"
  sleep 600
done
[ -n "$score" ] || { say "no child-122 score after 20 h"; exit 2; }
[ "$score" = "ERROR" ] && { say "child-122 submission ERROR: no reading"; echo "ERROR" > $WT/reports/val/c122/reading.txt; exit 3; }
read verdict < <($PY -c "
s = round(float('$score'), 3); d = round(s - 0.509, 3)
print('pass' if d >= 0.004 else ('closed' if d <= -0.004 else 'neutral'))")
say "child-122 = $score -> Delta vs 0.509 = $($PY -c "print(round(float('$score') - 0.509, 3))") -> $verdict (D-2026-11-27-01)"
echo "child-122 $score $verdict" > $WT/reports/val/c122/reading.txt
[ "$verdict" = "pass" ] || exit 0

# pass branch: child-123 on account 1 after the reset
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611280005 ]; do sleep 300; done
for i in $(seq 1 36); do
  left=$(timeout 200 $PY scripts/gpu_quota.py 2>/dev/null | awk '/gpu_quota HOURS/ {print $NF}')
  $PY -c "import sys; sys.exit(0 if float('${left:-0}' or 0) >= 0.6 else 1)" && break
  say "account 1 GPU left ${left:-?} h; waiting"
  sleep 600
done
st=$(timeout 120 kaggle kernels status rafiurrahman01/$SLUG 2>&1 | tail -1)
case "$st" in *RUNNING*|*QUEUED*|*COMPLETE*) say "child-123 already has a version: $st" ;;
  *) out=$(PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1); say "push child-123: $out" ;;
esac
exec bash $RW/scripts/genchild_chain_wt.sh $SLUG $RW/reports/val/g116 c123 g2m $WT 1
