#!/usr/bin/env bash
# gen-S CHILD chain (22 Nov 2026), account 1 only (the children read the RNN index, a private output of rafiurrahman01).
# usage: genchild_chain_wt.sh SLUG REFDIR TAG VARIANT WORKTREE   (copy of deep-research-gpu genchild_chain.sh for kernels pushed by hand from WORKTREE, 24 Nov)
# scripts/acct1_pusher.sh pushes EXP/EXP002/kernels/SLUG (it must be listed in tmp/chains/acct1_order.txt); this chain waits
# for that version, waits for COMPLETE, downloads submission.csv + gens_audit.json + logs and checks: format, molecule order =
# REFDIR's commit submission, the gen-S cell ran without failure as VARIANT on 400 molecules, its commit smoke scored real
# candidates (and, for merged variants, generated products), and the lists equal REFDIR's commit lists for >= 97 % of
# molecules (commit runs write the base's placeholder answers; the variant only changes lists in Kaggle's scoring rerun).
# Then it queues the kernel for scripts/daily_submit.sh. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
SLUG=$1; REF=$2; TAG=$3; VAR=$4; WT=$5; FRAG=${6:-auto}   # FRAG 1/0: g2m MetFrag expected on/off (default: 'genmf' in SLUG)
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $TAG: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
KD=$WT/EXP/EXP002/kernels/$SLUG
K=rafiurrahman01/$SLUG
Q=reports/submit_queue.txt
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
[ -s "$REF/submission.csv" ] || { say "reference submission missing: $REF"; exit 1; }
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
D=$WT/reports/val/$TAG; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && [ -s "$D/gens_audit.json" ] && break
  sleep 120
done
chk=$(PYTHONIOENCODING=utf-8 $PY - "$D" "$REF" "$TAG" "$VAR" "$SLUG" "$FRAG" <<'EOF'
import json, sys
import pandas as pd
d, ref, tag, var, slug, frag = sys.argv[1:7]
want_frag = (frag == '1') if frag in ('0', '1') else ('genmf' in slug)
bad, info = [], {}
try:
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    s, r = rd(f'{d}/submission.csv'), rd(f'{ref}/submission.csv')
    a = json.load(open(f'{d}/gens_audit.json'))
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != r.molecule_id.tolist(): bad.append('molecule order differs from the reference')
    L, R = s.smiles.str.split(';'), r.smiles.str.split(';')
    if L.map(len).min() < 1 or L.map(len).max() > 25: bad.append('list length')
    same = sum(x == y for x, y in zip(L, R)) / len(s)
    if same < 0.97: bad.append(f'lists equal to the reference commit lists only {same:.3f}')
    if 'status' in a: bad.append(f"cell failed: {a.get('status')}")
    if a.get('variant') != var or a.get('molecules') != 400: bad.append(f"audit variant/molecules {a.get('variant')}/{a.get('molecules')}")
    if a.get('rdkit') != '2026.03.3' or a.get('topk') != 500 or a.get('beta') != 0.25: bad.append(f"rdkit/topk/beta {a.get('rdkit')}/{a.get('topk')}/{a.get('beta')}")
    sm = a.get('smoke') or {}
    dg = sm.get('diag') or {}
    if dg.get('models', 0) < 2 or sm.get('molecules', 0) < 1 or sm.get('finite_share', 0) < 0.9: bad.append(f'smoke {sm}')
    if var.startswith('g2m') and (a.get('gen_smoke') or {}).get('products', 0) < 1: bad.append(f"gen-M smoke made no products {a.get('gen_smoke')}")
    if a.get('frag') != want_frag: bad.append(f"MetFrag flag {a.get('frag')} does not match the expected {want_frag}")
    if want_frag and ((a.get('gen_smoke') or {}).get('frag_head', 0) < 1 or (a.get('gen_smoke') or {}).get('frag_errors')): bad.append(f"MetFrag smoke {a.get('gen_smoke')}")
    info = {k: a.get(k) for k in ('variant', 'k', 'frag', 'n_ins', 'with_formula', 'requested', 'chosen', 'inserted', 'inserted_items', 'arb_fired',
                                  'gen_smoke', 'seconds', 'smoke', 'left_s_before_smoke')}
    info['lists_same'] = round(same, 4)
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
