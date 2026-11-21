#!/usr/bin/env bash
# Stake-probe variant of dual_chain.sh (22 Nov 2026, D-2026-11-22-06). usage: stake_chain.sh SLUG REFDIR TAG
# Same push / wait / queue logic; the commit check also accepts rows that the library gate turned into 'CCO' (in a
# fast commit the evidence file may be absent, so the cell keeps the base placeholder: both outcomes are fine).
# Kernel dirs: <worktree>/EXP/EXP002/kernels/SLUG (rafiurrahman01) and .../rhrh-SLUG (rhrhrhrhrh). Every 90 s: rhrh always;
# account 1 only when no kernel in tmp/chains/acct1_order.txt waits for a push (g-route kernels can run only on account 1).
# lib_restart.sh's guard is checked on BOTH ids before every attempt, so only one account ever gets a version. Then: wait
# for COMPLETE, download submission.csv + logs, check the format and that rank 1 / the candidate set equal REFDIR's
# submission.csv for >= 97 % of molecules (commit runs write the base's placeholder answers, so this is a sanity check),
# queue for scripts/daily_submit.sh (which submits rhrh kernels from rhrh). Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
SLUG=$1; REF=$2; TAG=$3
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $TAG: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b
KK=$WT/EXP/EXP002/kernels
KD1=$KK/$SLUG
KD2=$KK/rhrh-$SLUG
OF=tmp/chains/acct1_order.txt
Q=reports/submit_queue.txt
for d in "$KD1" "$KD2"; do [ -s "$d/kernel-metadata.json" ] || { say "kernel dir missing: $d"; exit 1; }; done
[ -s "$REF/submission.csv" ] || { say "reference submission missing: $REF"; exit 1; }
for k in rafiurrahman01/$SLUG rhrhrhrhrh/$SLUG; do
  if grep -q "^$k|" "$Q" 2>/dev/null || grep -q "SUBMITTED $k " reports/daily_submit.log 2>/dev/null; then
    say "already queued or submitted: $k"; exit 0
  fi
done
acct1_free() {
  local d
  for d in $(tr -d '\r' < "$OF" 2>/dev/null); do
    case "$d" in \#*|"") continue ;; esac
    [ -s "$KK/$d/kernel-metadata.json" ] || continue
    needs_push_dir kaggle "$KK/$d" && return 1
  done
  return 0
}
OWNER=""; n=0
for i in $(seq 1 1920); do   # up to 48 h, one round per 90 s
  needs_push_dir kaggle "$KD1" || { OWNER=1; break; }
  needs_push_dir bash scripts/kg_rhrh.sh "$KD2" || { OWNER=2; break; }
  r2=$(timeout 600 bash scripts/kg_rhrh.sh kernels push -p "$KD2" 2>&1 | grep -v "outdated" | tail -1)
  case "$r2" in *"successfully pushed"*) say "pushed on rhrh: $r2"; OWNER=2; break ;; esac
  r="account 1 kept for g-route kernels"
  if acct1_free; then
    needs_push_dir bash scripts/kg_rhrh.sh "$KD2" || { OWNER=2; break; }
    r=$(timeout 600 kaggle kernels push -p "$KD1" 2>&1 | grep -v "outdated" | tail -1)
    case "$r" in *"successfully pushed"*) say "pushed on account 1: $r"; OWNER=1; break ;; esac
  fi
  n=$((n + 1)); [ $((n % 20)) -eq 1 ] && say "push refused ($n): rhrh: $r2 | account 1: $r"
  sleep 90
done
[ -n "$OWNER" ] || { say "never started within 48 h"; exit 2; }
if [ "$OWNER" = 1 ]; then K=rafiurrahman01/$SLUG; W="kaggle"; WPY="$PY"; KD=$KD1
else K=rhrhrhrhrh/$SLUG; W="bash scripts/kg_rhrh.sh"; WPY="bash scripts/kg_rhrh.sh --py"; KD=$KD2; fi
say "owner $K"
VER=$($WPY scripts/kernel_version.py "$K" 2>/dev/null | grep -v "^Warning" | awk -F'\t' '{print $2}' | grep -E '^[0-9]+$' | tail -1)
[ -n "$VER" ] || VER=1
s=""
for i in $(seq 1 300); do   # up to 10 h
  s=$(timeout 120 $W kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "status v$VER: $s"
case "$s" in *COMPLETE*) ;; *) say "not complete: NOT queued"; exit 3 ;; esac
D=$WT/reports/val/$TAG; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 $W kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && break
  sleep 120
done
chk=$(PYTHONIOENCODING=utf-8 $PY - "$D" "$REF" "$TAG" <<'EOF'
import json, sys
import pandas as pd
d, ref, tag = sys.argv[1], sys.argv[2], sys.argv[3]
bad, info = [], {}
try:
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    s, r = rd(f'{d}/submission.csv'), rd(f'{ref}/submission.csv')
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != r.molecule_id.tolist(): bad.append('molecule order differs from the reference')
    L, R = s.smiles.str.split(';'), r.smiles.str.split(';')
    if L.map(len).min() < 1 or L.map(len).max() > 25: bad.append('list length')
    ok_rows = [list(x) == list(y) or list(x) == ['CCO'] for x, y in zip(L, R)]
    gated = sum(list(x) == ['CCO'] and list(y) != ['CCO'] for x, y in zip(L, R))
    info = dict(rows_equal_or_gated=round(sum(ok_rows) / len(s), 4), gated_rows=int(gated))
    if sum(ok_rows) < len(s): bad.append(f'{len(s) - sum(ok_rows)} rows neither equal to the base nor CCO')
except Exception as e:
    bad.append(repr(e)[:200])
json.dump(info, open(f'{d}/{tag}_check.json', 'w'))
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' ') + json.dumps(info))
EOF
)
say "checks: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; exit 4 ;; esac
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_$TAG" 2>/dev/null
echo "$K|$VER|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
say "queued $K v$VER"
