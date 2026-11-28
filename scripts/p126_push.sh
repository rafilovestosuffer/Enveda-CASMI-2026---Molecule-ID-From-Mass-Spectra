#!/usr/bin/env bash
# D-2026-11-28-00 executor (28 Nov 2026): pushes one of the three 28 Nov builds after the 00:00 UTC GPU reset and hands it
# to the existing commit-check-queue chain. Never submits (scripts/daily_submit.sh does that from the queue).
#   bash p126_push.sh probe TAG SLUG   rhrh probe: push, wait COMPLETE, check vt_lists.json holds > 50 candidates for a smoke
#                                      molecule (K 300 took effect) and the log shows 'neural rerank 12/12', then
#                                      fork_chain_rhrh.sh (format check + queue line)
#   bash p126_push.sh child            child-126 on account 1: push, then genchild_chain_wt.sh (checks vs child-116's commit)
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84
RW=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/research-score-improvement-915e07
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
MODE=$1; TAG=${2:-c126}; SLUG=${3:-enveda-exp002-c126-genmf-kmax1}
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $TAG: $*" | tee -a "$LOG"; }

until [ "$(date -u +%Y%m%d%H%M)" -ge 202611280005 ]; do sleep 300; done

# 28 Nov: every Kaggle call goes through kpush_safe.sh (hard deadline + Windows process-tree kill): MSYS `timeout` does
# not kill a hung native kaggle.exe / python.exe (p126g: a push hung 13 min, a status call 5+ min)
KS=$WT/scripts/kpush_safe.sh
if [ "$MODE" = child ]; then
  K=rafiurrahman01/$SLUG; KD=$WT/EXP/EXP002/kernels/$SLUG
  Q="python scripts/gpu_quota.py"; W="kaggle"   # hermes-venv python (has kaggle); the project .venv has not
else
  K=rhrhrhrhrh/$SLUG; KD=$WT/EXP/EXP002/kernels/rhrh-$SLUG
  Q="bash scripts/kg_rhrh.sh --py scripts/gpu_quota.py"; W="bash scripts/kg_rhrh.sh"
fi
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing: $KD"; exit 1; }
for i in $(seq 1 36); do
  left=$(KS_ALL=1 bash $KS 200 $Q 2>/dev/null | awk '/gpu_quota HOURS/ {print $NF}')
  $PY -c "import sys; sys.exit(0 if float('${left:-0}' or 0) >= 0.6 else 1)" && break
  say "GPU left ${left:-?} h; waiting"
  sleep 600
done
st=$(bash $KS 120 $W kernels status "$K" 2>&1 | tail -1)
case "$st" in *RUNNING*|*QUEUED*|*COMPLETE*) say "already has a version: $st" ;;
  *) # 28 Nov: other projects' gpu-tool jobs can hold both GPU sessions of the account; retry every 3 min for up to 12 h
     for t in $(seq 1 240); do
       out=$(bash $KS 1200 $W kernels push -p "$KD" 2>&1 | tail -1)
       case "$out" in *"successfully pushed"*) say "push: $out"; break ;; esac
       [ $((t % 10)) -eq 1 ] && say "push refused (try $t): $out"
       sleep 180
     done
     case "$out" in *"successfully pushed"*) ;; *) say "push never accepted in 12 h"; exit 5 ;; esac ;;
esac

if [ "$MODE" = child ]; then
  exec bash $RW/scripts/genchild_chain_wt.sh $SLUG $RW/reports/val/g116 $TAG g2m $WT 1
fi

# probe: wait for the commit, check that the wide tier really ran, then the queue chain
sleep 120   # 28 Nov: right after a re-push the status call can still return the previous version's ERROR
s=""
for i in $(seq 1 120); do   # up to 4 h
  s=$(bash $KS 120 $W kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "commit status: $s"
case "$s" in *COMPLETE*) ;; *) say "commit not complete: NOT queued"; exit 3 ;; esac
D=$WT/reports/val/$TAG; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 bash $KS 900 $W kernels output "$K" -p "$D" \
    --file-pattern '(^vt_lists[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/vt_lists.json" ] && break
  sleep 120
done
chk=$($PY - "$D" "$SLUG" <<'EOF'
import json, sys, glob, os, re
d, slug = sys.argv[1], sys.argv[2]
bad = []
pat = os.environ.get('EXTRA_PAT')   # D-2026-11-28-01: probe-specific line the commit log must contain (e.g. the GLACIER term)
try:
    v = json.load(open(f'{d}/vt_lists.json'))
    n = [len(r.get('smiles') or []) for r in v.values()]
    sn = [len(r.get('sn') or []) for r in v.values()]
    if not n or max(n) <= 50: bad.append(f'max kept {max(n) if n else 0} <= 50 (K 300 not applied)')
    if not sn or max(sn) <= 40: bad.append(f'max re-ordered {max(sn) if sn else 0} <= 40 (NEURAL_K 300 not applied)')
    log = open(f'{d}/{slug}.log', encoding='utf-8', errors='replace').read()
    if 'neural rerank 12/12' not in log: bad.append('no "neural rerank 12/12" in the commit log')
    if pat and not re.search(pat, log): bad.append(f'no match for {pat!r} in the commit log')
    info = f'molecules {len(n)}, kept max {max(n) if n else 0}, re-ordered max {max(sn) if sn else 0}'
except Exception as e:
    bad.append(repr(e)[:200]); info = ''
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' | ') + info)
EOF
)
say "wide-tier check: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; exit 4 ;; esac
exec bash $RW/scripts/fork_chain_rhrh.sh $SLUG $TAG $WT
