#!/usr/bin/env bash
# Commit-wait-queue chain for a kernel already pushed on rafiurrahman01 (account 1) with a FAST commit (23 Nov 2026, child-115).
# usage: fork_chain_acct1.sh SLUG TAG WORKTREE [LOGNEEDLE]   (LOGNEEDLE: a line the commit log must contain, e.g. a self-test)
# Waits for COMPLETE (re-arm safe: up to 10 h per start), downloads submission.csv + logs into WORKTREE/reports/val/TAG,
# checks the CSV format (400 rows, molecule order = sample_submission, 1-25 candidates) and appends the queue line for
# scripts/daily_submit.sh. Fast commits write the sample file, so no list check.
# Never pushes, never submits. Writes tmp/chains/TAG.done when it has queued (or refused for a format error).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
SLUG=$1; TAG=$2; WT=$3; NEEDLE=${4:-}
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $TAG: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
K=rafiurrahman01/$SLUG; W="kaggle"; KD=$WT/EXP/EXP002/kernels/$SLUG
Q=reports/submit_queue.txt
if grep -q "^$K|" "$Q" 2>/dev/null || grep -q "SUBMITTED $K " reports/daily_submit.log 2>/dev/null; then
  say "already queued or submitted: $K"; date -u > tmp/chains/$TAG.done; exit 0
fi
VER=$($PY scripts/kernel_version.py "$K" 2>/dev/null | grep -v "^Warning" | awk -F'\t' '{print $2}' | grep -E '^[0-9]+$' | tail -1)
[ -n "$VER" ] || VER=1
s=""
for i in $(seq 1 300); do   # up to 10 h
  s=$(timeout 120 $W kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  [ $((i % 15)) -eq 1 ] && say "waiting v$VER: $s"
  sleep 120
done
say "status v$VER: $s"
case "$s" in *COMPLETE*) ;; *ERROR*|*CANCEL*) say "not complete: NOT queued"; date -u > tmp/chains/$TAG.done; exit 3 ;;
  *) say "still not complete after 10 h; supervisor will re-arm"; exit 3 ;; esac
D=$WT/reports/val/$TAG; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 $W kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && break
  sleep 120
done
chk=$(PYTHONIOENCODING=utf-8 $PY - "$D" <<'EOF'
import sys
import pandas as pd
d = sys.argv[1]
bad = []
try:
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    s = rd(f'{d}/submission.csv'); ss = rd('data/raw/sample_submission.csv')
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != ss.molecule_id.tolist(): bad.append('molecule order differs from sample_submission')
    L = s.smiles.str.split(';')
    if L.map(len).min() < 1 or L.map(len).max() > 25: bad.append('list length')
except Exception as e:
    bad.append(repr(e)[:200])
print('OK' if not bad else 'BAD ' + '; '.join(bad))
EOF
)
if [ -n "$NEEDLE" ]; then
  if grep -rqsF -- "$NEEDLE" "$D" --include='*.log' --include='*.json'; then chk="$chk; log has: $NEEDLE"
  else chk="BAD commit log lacks: $NEEDLE ($chk)"; fi
fi
say "checks: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; date -u > tmp/chains/$TAG.done; exit 4 ;; esac
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_$TAG" 2>/dev/null
echo "$K|$VER|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
say "queued $K v$VER"
date -u > tmp/chains/$TAG.done
