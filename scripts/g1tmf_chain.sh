#!/usr/bin/env bash
# g1tmf probe chain (D-2026-11-22-16), 22 Nov 2026: child-106 + gen-S cell variant g1tm WITH the MetFrag order (expA227), list = the single top NEW
# structure among MERGED candidates (top 500 RNN groups of the rank-1 formula + DeeperNet c3t / A128 one-step products of the
# base list) under z(FPNet) + 0.25 ln(1 + count), base list excluded by the scorer key. Not a final pick. scripts/acct1_pusher.sh pushes it
# on account 1 (order file tmp/chains/acct1_order.txt); this chain waits for that version, waits for COMPLETE, downloads
# submission.csv + gens_audit.json + logs, checks that the gen-S cell and its FPNet runner ran (commit = placeholder lists;
# real lists only in Kaggle's scoring rerun) and queues it for scripts/daily_submit.sh.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) g1tmf: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b
PR=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488/reports/val/probes_c106
KD=$WT/EXP/EXP002/kernels/enveda-exp002-probe-g1tmf-c106
K=rafiurrahman01/enveda-exp002-probe-g1tmf-c106
Q=reports/submit_queue.txt
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
if grep -q "^$K|" "$Q" 2>/dev/null || grep -q "SUBMITTED $K " reports/daily_submit.log 2>/dev/null; then
  say "already queued or submitted"; exit 0
fi
for i in $(seq 1 2160); do needs_push_dir kaggle "$KD" || break; sleep 120; done   # up to 72 h for acct1push
if needs_push_dir kaggle "$KD"; then say "never started within 72 h"; exit 2; fi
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
D=$WT/reports/val/g1tmf; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && [ -s "$D/gens_audit.json" ] && break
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
    a = json.load(open(f'{d}/gens_audit.json'))
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != r1.molecule_id.tolist(): bad.append('molecule order differs from child-106')
    if s.smiles.str.split(';').map(len).max() != 1: bad.append('g1tmf lists must hold exactly one structure')
    if 'status' in a: bad.append(f"cell failed: {a.get('status')}")
    if a.get('variant') != 'g1tm' or a.get('molecules') != 400: bad.append(f"audit variant/molecules {a.get('variant')}/{a.get('molecules')}")
    if a.get('rdkit') != '2026.03.3' or a.get('topk') != 500 or a.get('beta') != 0.25: bad.append(f"rdkit/topk/beta {a.get('rdkit')}/{a.get('topk')}/{a.get('beta')}")
    # commit lists are the fast-path placeholders (CO;CCO;...), so the real FPNet runner is checked by the cell's commit
    # smoke test on three common NP formulas (gens_audit['smoke']); the scoring rerun skips the smoke
    sm = a.get('smoke') or {}
    dg = sm.get('diag') or {}
    if dg.get('models', 0) < 2 or sm.get('molecules', 0) < 1 or sm.get('finite_share', 0) < 0.9: bad.append(f'smoke {sm}')
    if a.get('nform') != 1: bad.append(f"nform {a.get('nform')}")
    if (a.get('gen_smoke') or {}).get('products', 0) < 1: bad.append(f"gen-M smoke made no products {a.get('gen_smoke')}")
    if (a.get('gen_smoke') or {}).get('frag_head', 0) < 1 or (a.get('gen_smoke') or {}).get('frag_errors'): bad.append(f"MetFrag smoke {a.get('gen_smoke')}")
    info = {k: a.get(k) for k in ('with_formula', 'requested', 'gen_rows', 'chosen', 'chosen_src', 'gen_main', 'gen_smoke', 'seconds', 'runner', 'smoke', 'left_s_before_smoke')}
    info['cco_rows'] = int((s.smiles == 'CCO').sum())
except Exception as e:
    bad.append(repr(e)[:200])
json.dump(info, open(f'{d}/g1tmf_check.json', 'w'))
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' ') + json.dumps(info))
EOF
)
say "checks: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; exit 4 ;; esac
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_g1tmf" 2>/dev/null
echo "$K|$VER|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
say "queued $K v$VER"
