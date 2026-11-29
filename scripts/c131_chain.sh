#!/usr/bin/env bash
# D-2026-11-29-04 executor (29 Nov 2026): child-131 = child-129's build + --gl-strat --gl-2gpu (on child-116), child-132 =
# child-130's build + the same (on child-119), account 1. Copy of c129_chain.sh with three changes: tag / slug from the
# arguments; the commit log must also show the 2-GPU split with both halves ok; the gate is probe P126GD read BAND FIRST
# (D-2026-11-29-03: a score >= 0.10 is not a reading, so it never passes), then >= 0.029.
#   1. waits for the commit, downloads submission.csv + gens_audit.json + logs into reports/val/$TAG and runs
#      genchild_chain_wt.sh's checks against child-116's commit (format, molecule order, lists equal >= 97 %, gen-S audit
#      g2m + MetFrag) plus 'glacier term 10-12/12 molecules' in the commit log;
#   2. waits for probe P126GD's public score (the team's submission list) and appends the queue line for
#      scripts/daily_submit.sh only if 0.029 <= P126GD < 0.10 (band first, D-2026-11-29-03 / -04).
# Never submits. Every Kaggle call goes through kpush_safe.sh (hard deadline + Windows tree kill).
#   usage: bash c131_chain.sh SLUG TAG   (enveda-exp002-c131-gl2-v509-genmf-rank3 c131 | enveda-exp002-c132-gl2-ownq c132)
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84
RW=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/research-score-improvement-915e07
KS=$WT/scripts/kpush_safe.sh; PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
SLUG=$1; TAG=$2
K=rafiurrahman01/$SLUG; KD=$WT/EXP/EXP002/kernels/$SLUG; REF=$RW/reports/val/g116
Q=reports/submit_queue.txt; LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $TAG: $*" | tee -a "$LOG"; }
queued() { grep -q "^$K|" "$Q" 2>/dev/null || grep -q "SUBMITTED $K " reports/daily_submit.log 2>/dev/null; }
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing: $KD"; exit 1; }
[ -s "$REF/submission.csv" ] || { say "reference submission missing: $REF"; exit 1; }
if queued; then say "already queued or submitted"; exit 0; fi

s=""
for i in $(seq 1 360); do   # up to 12 h (the GPU queue after the weekly reset ran 3 h+)
  s=$(bash $KS 120 kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "commit status: $s"
case "$s" in *COMPLETE*) ;; *) say "commit not complete: NOT queued"; exit 3 ;; esac
D=$WT/reports/val/$TAG; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 bash $KS 900 kaggle kernels output "$K" -p "$D" \
    --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && [ -s "$D/gens_audit.json" ] && break
  sleep 120
done
chk=$(PYTHONIOENCODING=utf-8 $PY - "$D" "$REF" "$TAG" g2m "$SLUG" <<'EOF'
import json, re, sys
import pandas as pd
d, ref, tag, var, slug = sys.argv[1:6]
want_frag = True   # child-116 and child-119 lineages both carry the g2m cell with MetFrag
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
    if (a.get('gen_smoke') or {}).get('products', 0) < 1: bad.append(f"gen-M smoke made no products {a.get('gen_smoke')}")
    if a.get('frag') != want_frag: bad.append(f"MetFrag flag {a.get('frag')} does not match the expected {want_frag}")
    if want_frag and ((a.get('gen_smoke') or {}).get('frag_head', 0) < 1 or (a.get('gen_smoke') or {}).get('frag_errors')): bad.append(f"MetFrag smoke {a.get('gen_smoke')}")
    log = open(f'{d}/{slug}.log', encoding='utf-8', errors='replace').read()
    g = re.search(r'glacier term (\d+)/(\d+) molecules', log)
    if not g or int(g.group(1)) < 10: bad.append(f"glacier term {g.group(0) if g else 'missing'} (need >= 10/12)")
    gs = re.search(r'glacier scores for [^\n]*', log)
    if not re.search(r'\[vt\] glacier on 2 GPUs: \d+ \+ \d+ molecules', log): bad.append('no 2-GPU GLACIER split in the log')
    if len(re.findall(r"\[gl[01]\] \{'status': 'ok'", log)) != 2: bad.append('GLACIER halves not both ok')
    info = {k: a.get(k) for k in ('variant', 'frag', 'inserted', 'gen_smoke', 'seconds', 'smoke')}
    info['lists_same'] = round(same, 4); info['glacier'] = (g.group(0) if g else None, gs.group(0)[:120] if gs else None)
except Exception as e:
    bad.append(repr(e)[:200])
json.dump(info, open(f'{d}/{tag}_check.json', 'w'))
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' ') + json.dumps(info))
EOF
)
say "checks: $chk"
case "$chk" in OK*) ;; *) say "NOT queued"; exit 4 ;; esac

# 2. the gate: probe P126GD's public score, band first (D-2026-11-29-03 (3)/(4))
for i in $(seq 1 288); do   # up to 48 h, every 10 min
  sc=$(KS_ALL=1 bash $KS 200 kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | \
       PYTHONIOENCODING=utf-8 $PY -c "
import sys, csv
rows = [x for x in csv.reader(sys.stdin) if len(x) >= 6 and x[0].isdigit() and x[3].startswith('exp002 PROBE P126GD ')]
st = [x[4] for x in rows]
done = [x for x in rows if 'COMPLETE' in x[4] and x[5]]
print(f'SCORE {max(float(x[5]) for x in done)}' if done else ('ERROR' if st and all('ERROR' in t for t in st) else ('WAIT' if st else 'NONE')))
" 2>/dev/null)
  [ $((i % 18)) -eq 1 ] && say "P126GD: ${sc:-?}"
  case "$sc" in SCORE*|ERROR) break ;; esac
  sleep 600
done
case "$sc" in
  SCORE*) v=${sc#SCORE }
          if $PY -c "import sys; v = float('$v'); sys.exit(0 if 0.029 - 1e-9 <= v < 0.10 else 1)"; then
            if queued; then say "P126GD $v passes, but already queued or submitted"; exit 0; fi
            cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_$TAG" 2>/dev/null
            echo "$K|1|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
            say "P126GD $v in [0.029, 0.10): queued $K v1"
          else
            say "P126GD $v outside [0.029, 0.10): $TAG NOT queued (D-2026-11-29-04)"; exit 5
          fi ;;
  *) say "P126GD no score (${sc:-?}): $TAG NOT queued"; exit 6 ;;
esac
