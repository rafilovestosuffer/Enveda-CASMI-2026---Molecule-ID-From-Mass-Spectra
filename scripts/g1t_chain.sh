#!/usr/bin/env bash
# g1t probe chain (expA224, D-2026-11-22-01), 22 Nov 2026: child-106 + gen cell, list = the single top NEW generated NP
# structure (Tay et al. 2023 RNN samples, sampling-count order, formula of child-106's rank 1, child-106's 25 excluded by
# the scorer's exact key). Not a final pick. scripts/fastpush_acct1_g1t.sh pushes it on account 1; this chain waits for
# that version, waits for COMPLETE, downloads submission.csv + gen_audit.json + logs, checks that the gen cell ran with the
# pinned RDKit and the attached index (commit = placeholder lists; real lists only in Kaggle's scoring rerun) and queues it
# for scripts/daily_submit.sh.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) g1t: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b
PR=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488/reports/val/probes_c106
KD=$WT/EXP/EXP002/kernels/enveda-exp002-probe-g1t-c106
K=rafiurrahman01/enveda-exp002-probe-g1t-c106
Q=reports/submit_queue.txt
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
if grep -q "^$K|" "$Q" 2>/dev/null || grep -q "SUBMITTED $K " reports/daily_submit.log 2>/dev/null; then
  say "already queued or submitted"; exit 0
fi
for i in $(seq 1 1440); do needs_push_dir kaggle "$KD" || break; sleep 120; done   # up to 48 h for fastpush1g
if needs_push_dir kaggle "$KD"; then say "never started within 48 h"; exit 2; fi
say "kernel has a version; waiting for completion"
VER=$($PY scripts/kernel_version.py "$K" 2>/dev/null | grep -v "^Warning" | awk -F'\t' '{print $2}' | grep -E '^[0-9]+$' | tail -1)
[ -n "$VER" ] || VER=1
s=""
for i in $(seq 1 300); do   # up to 10 h
  s=$(timeout 120 kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "status v$VER: $s"
case "$s" in *COMPLETE*) ;; *) say "not complete: NOT queued"; exit 3 ;; esac
D=$WT/reports/val/g1t; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|^gen_audit[.]json$|^p5tail_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && [ -s "$D/gen_audit.json" ] && break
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
    r1 = rd(f'{pr}/r1/submission.csv')
    a = json.load(open(f'{d}/gen_audit.json'))
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != r1.molecule_id.tolist(): bad.append('molecule order differs from child-106')
    L = s.smiles.str.split(';')
    if L.map(len).max() != 1: bad.append('g1t lists must hold exactly one structure')
    if a.get('variant') != 'g1t' or a.get('molecules') != 400: bad.append(f"audit variant/molecules {a.get('variant')}/{a.get('molecules')}")
    if a.get('exact_key') is not True or a.get('rdkit') != '2026.03.3': bad.append(f"key {a.get('exact_key')} rdkit {a.get('rdkit')}")
    if 'gen_index.parquet' not in str(a.get('index')): bad.append('index not attached')
    info = {k: a.get(k) for k in ('with_formula', 'with_gen', 'gen_rows', 'seconds', 'index', 'exact_key', 'rdkit')}
    info['cco_rows'] = int((s.smiles == 'CCO').sum())
except Exception as e:
    bad.append(repr(e)[:200])
json.dump(info, open(f'{d}/g1t_check.json', 'w'))
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' ') + json.dumps(info))
EOF
)
say "checks: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; exit 4 ;; esac
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_g1t" 2>/dev/null
echo "$K|$VER|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
say "queued $K v$VER"
