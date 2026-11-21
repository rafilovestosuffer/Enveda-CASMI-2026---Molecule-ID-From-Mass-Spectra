#!/usr/bin/env bash
# child-108 chain, dual-account version (22 Nov 2026; replaces c108_chain.sh, which tried account 1 only and so waited
# behind the g-route probes there). child-106 with SPEC_W 0.12 -> 0.0 (D-2026-11-21-02). Every 90 s: team account 2
# (rhrhrhrhrh) always; team account 1 (rafiurrahman01) only when no kernel in tmp/chains/acct1_order.txt waits for a push
# (g-route kernels can run only on account 1, so they keep priority there). Before EVERY attempt lib_restart.sh's guard is
# checked on BOTH kernel ids, so only one account ever gets a version and nothing is pushed twice. Then it waits for that
# kernel's COMPLETE, downloads submission.csv + logs with that account, runs c108_chain.sh's mechanical check (rank 1 and
# candidate set equal to child-106's visible-test lists, rebuilt from the rank-map probe outputs, for >= 97 % of molecules)
# and queues that one kernel for scripts/daily_submit.sh (which submits rhrh kernels from rhrh).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c108: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b
PR=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488/reports/val/probes_c106
KK=$WT/EXP/EXP002/kernels
SLUG=enveda-exp002-c108-specw0
KD1=$KK/$SLUG
KD2=$KK/rhrh-$SLUG
OF=tmp/chains/acct1_order.txt
Q=reports/submit_queue.txt
for d in "$KD1" "$KD2"; do [ -s "$d/kernel-metadata.json" ] || { say "kernel dir missing: $d"; exit 1; }; done
for k in rafiurrahman01/$SLUG rhrhrhrhrh/$SLUG; do
  if grep -q "^$k|" "$Q" 2>/dev/null || grep -q "SUBMITTED $k " reports/daily_submit.log 2>/dev/null; then
    say "already queued or submitted: $k"; exit 0
  fi
done
acct1_free() {   # 0 = no g-route kernel in the order file waits for an account-1 push
  local d
  for d in $(tr -d '\r' < "$OF" 2>/dev/null); do
    case "$d" in \#*|""|*c108*) continue ;; esac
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
D=$WT/reports/val/c108; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 $W kernels output "$K" -p "$D" \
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
