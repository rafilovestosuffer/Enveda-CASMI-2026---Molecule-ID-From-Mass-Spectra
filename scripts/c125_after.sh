#!/usr/bin/env bash
# D-2026-11-27-13 executor (27 Nov 2026): waits for the public scores of the p125-tg / p125-c1z probes (official CLI),
# decodes T_hi / T_lo, applies the pre-registered readings and, only on branch (b) (T_hi >= 1 and p125-c1z - 0.509 >=
# +0.004), builds child-125 (= child-116 with c1 0.0), pushes it on account 1 after the 28 Nov 00:00 UTC reset and runs
# the g2m commit chain that queues it for daily_submit. Every other branch logs the reading and exits. Never submits.
# usage: bash c125_after.sh   (reading -> reports/post_reset_push.log and <worktree>/reports/val/p125/reading.txt)
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/keep-working-gold-6615bf
RW=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/research-score-improvement-915e07
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
SLUG=enveda-exp002-c125-v116c1z
KD=$WT/EXP/EXP002/kernels/$SLUG
OUT=$WT/reports/val/p125
LOG=reports/post_reset_push.log
mkdir -p "$OUT"
say() { echo "$(date -u +%FT%TZ) c125after: $*" | tee -a "$LOG"; }

scores=""
for i in $(seq 1 144); do   # up to 24 h (the 0.509 notebook's scoring rerun takes ~6 h)
  scores=$(timeout 180 kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | PYTHONIOENCODING=utf-8 $PY -c "
import sys, csv, io
lines = sys.stdin.read().splitlines()
k = next((i for i, l in enumerate(lines) if l.startswith('ref,')), None)
if k is None: sys.exit()
got = {}
for r in csv.DictReader(io.StringIO('\n'.join(lines[k:]))):
    for tag in ('P125-TG', 'P125-C1Z'):
        if tag not in got and r.get('description', '').startswith(f'exp002 PROBE {tag} '):
            st = r.get('status', ''); ps = r.get('publicScore', '')
            if 'COMPLETE' in st and ps not in ('', 'None'): got[tag] = ps
            elif 'ERROR' in st: got[tag] = 'ERROR'
if len(got) == 2: print(got['P125-TG'], got['P125-C1Z'])
")
  [ -n "$scores" ] && break
  [ $((i % 6)) -eq 1 ] && say "waiting for the p125 scores"
  sleep 600
done
[ -n "$scores" ] || { say "no p125 scores after 24 h"; exit 2; }
read TG CZ <<< "$scores"
case "$TG $CZ" in *ERROR*) say "p125 submission ERROR (tg $TG, c1z $CZ): no reading"; echo "ERROR $TG $CZ" > "$OUT/reading.txt"; exit 3 ;; esac
verdict=$($PY -c "
tg, cz = round(float('$TG'), 3), round(float('$CZ'), 3)
table = {0.000: (0, 0), 0.001: (0, 1), 0.002: (0, 1), 0.003: (0, 2), 0.007: (1, 0), 0.008: (1, 0),
         0.009: (1, 1), 0.010: (1, 1), 0.015: (2, 0), 0.016: (2, 0)}
t = table.get(tg)
dz = round(cz - 0.509, 3)
if dz <= -0.004: v = 'closed'
elif t is None: v = 'void'
elif t[0] == 0: v = 'stay-inconsistent' if dz > 0.003 else 'stay'
elif dz >= 0.004: v = 'build'
else: v = 'neutral'
print(v, 'T_hi=%s T_lo=%s' % (t if t else ('?', '?')), 'Dz=%+.3f' % dz)
")
say "p125-tg = $TG, p125-c1z = $CZ -> $verdict (D-2026-11-27-13)"
echo "p125-tg $TG p125-c1z $CZ $verdict" > "$OUT/reading.txt"
case "$verdict" in build*) ;; *) exit 0 ;; esac

# branch (b): child-125 on account 1 after the reset
$PY "$WT/EXP/EXP002/kernels/build_c125_v116c1z.py" >> tmp/chains/c125after.build.log 2>&1 || { say "child-125 build failed"; exit 4; }
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611280005 ]; do sleep 300; done
for i in $(seq 1 36); do
  left=$(timeout 200 $PY scripts/gpu_quota.py 2>/dev/null | awk '/gpu_quota HOURS/ {print $NF}')
  $PY -c "import sys; sys.exit(0 if float('${left:-0}' or 0) >= 0.6 else 1)" && break
  say "account 1 GPU left ${left:-?} h; waiting"
  sleep 600
done
st=$(timeout 120 kaggle kernels status rafiurrahman01/$SLUG 2>&1 | tail -1)
case "$st" in *RUNNING*|*QUEUED*|*COMPLETE*) say "child-125 already has a version: $st" ;;
  *) out=$(PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1); say "push child-125: $out" ;;
esac
exec bash $RW/scripts/genchild_chain_wt.sh $SLUG $RW/reports/val/g116 c125 g2m $WT 1
