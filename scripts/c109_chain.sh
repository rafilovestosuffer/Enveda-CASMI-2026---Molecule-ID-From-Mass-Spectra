#!/usr/bin/env bash
# child-109 chain (21 Nov 2026): public goodpjw2008 0.498 notebook unchanged (calibration of the new public frontier).
# Pushes rafiurrahman01/enveda-exp002-c109-aprior-uniq as soon as an account-1 GPU slot is free (one attempt per 90 s, so
# it gets the slot the expA218 replay frees before the 10-min c108 chain or other projects' queued jobs). lib_restart.sh's
# guard is checked before EVERY attempt, so a push that timed out but went through never creates a second version.
# Then waits for COMPLETE, downloads submission.csv + logs, checks the file format (the commit run writes the base's
# placeholder answers; the real lists exist only in Kaggle's scoring rerun) and queues it for scripts/daily_submit.sh.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c109: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b
PR=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488/reports/val/probes_c106
KD=$WT/EXP/EXP002/kernels/enveda-exp002-c109-aprior-uniq
K=rafiurrahman01/enveda-exp002-c109-aprior-uniq
Q=reports/submit_queue.txt
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
if grep -q "^$K|" "$Q" 2>/dev/null || grep -q "SUBMITTED $K " reports/daily_submit.log 2>/dev/null; then
  say "already queued or submitted"; exit 0
fi
n=0
for i in $(seq 1 1920); do   # up to 48 h, one attempt per 90 s
  needs_push_dir kaggle "$KD" || break
  r=$(timeout 600 kaggle kernels push -p "$KD" 2>&1 | grep -v "^Warning: Looks like you" | tail -1)
  case "$r" in
    *"successfully pushed"*) say "pushed: $r"; break ;;
    *) n=$((n + 1)); [ $((n % 20)) -eq 1 ] && say "push refused ($n): $r"; sleep 90 ;;
  esac
done
if needs_push_dir kaggle "$KD"; then say "never started within 48 h"; exit 2; fi
VER=$($PY scripts/kernel_version.py "$K" 2>/dev/null | grep -v "^Warning" | awk -F'\t' '{print $2}' | grep -E '^[0-9]+$' | tail -1)
[ -n "$VER" ] || VER=$(grep "c109: pushed:" "$LOG" | tail -1 | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1)
[ -n "$VER" ] || VER=1
s=""
for i in $(seq 1 300); do   # up to 10 h
  s=$(timeout 120 kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "status v$VER: $s"
case "$s" in *COMPLETE*) ;; *) say "not complete: NOT queued"; exit 3 ;; esac
D=$WT/reports/val/c109; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|_audit[.]json$|[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && break
  sleep 120
done
chk=$(PYTHONIOENCODING=utf-8 $PY - "$D" "$PR" <<'EOF'
import glob, json, sys
import pandas as pd
d, pr = sys.argv[1], sys.argv[2]
bad, info = [], {}
try:
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    s = rd(f'{d}/submission.csv')
    r1 = rd(f'{pr}/r1/submission.csv')
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != r1.molecule_id.tolist(): bad.append('molecule order differs from child-106')
    L = s.smiles.str.split(';')
    if L.map(len).min() < 1 or L.map(len).max() > 25: bad.append('list length')
    logs = ''.join(open(f, encoding='utf-8', errors='replace').read() for f in glob.glob(f'{d}/*.log'))
    info = dict(rank1_same_as_c106_commit=round(sum(x[0] == y for x, y in zip(L, r1.smiles.str.split(';').str[0])) / len(s), 4),
                log_bytes=len(logs), log_tracebacks=logs.count('Traceback'),
                aprior_mentions=logs.count('APRIOR'), uniq_mentions=logs.count('UNIQ'))
except Exception as e:
    bad.append(repr(e)[:200])
json.dump(info, open(f'{d}/c109_check.json', 'w'))
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' ') + json.dumps(info))
EOF
)
say "checks: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; exit 4 ;; esac
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c109" 2>/dev/null
echo "$K|$VER|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
say "queued $K v$VER"
