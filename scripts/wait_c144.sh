#!/usr/bin/env bash
# D-2026-12-01-09: wait for the P144B and child-144 commits (account 1), download their outputs, run the commit checks.
# Never queues or submits; prints the check lines and exits when both kernels are finished (or after ~5 h).
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
declare -A DONE
for i in $(seq 1 100); do
  for pair in p144b:enveda-exp002-p144b-icegl514 c144:enveda-exp002-c144-icegl514-g2m; do
    tag=${pair%%:*}; slug=${pair#*:}
    [ -n "${DONE[$tag]:-}" ] && continue
    s=$(timeout 120 kaggle kernels status "rafiurrahman01/$slug" 2>&1 | tail -1)
    case "$s" in
      *COMPLETE*|*ERROR*|*CANCEL*)
        DONE[$tag]="$s"; echo "$(date -u +%FT%TZ) $tag: $s"
        D=reports/val/$tag; mkdir -p "$D"
        for try in 1 2 3; do
          timeout 600 kaggle kernels output "rafiurrahman01/$slug" -p "$D" \
            --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
          [ -s "$D/submission.csv" ] && break
          sleep 60
        done
        ls -la "$D" | tail -n +2 ;;
    esac
  done
  [ -n "${DONE[p144b]:-}" ] && [ -n "${DONE[c144]:-}" ] && break
  sleep 180
done
echo "--- P144B fusion / pipeline lines"
grep -a -h -oE "(ICE\+GL|ICEGL|_FW|Fusion)[^\\\"]{0,240}" reports/val/p144b/*.log 2>/dev/null | sort | uniq | head -12
echo "--- child-144 fusion lines"
grep -a -h -oE "(ICE\+GL|ICEGL|_FW|Fusion)[^\\\"]{0,240}" reports/val/c144/*.log 2>/dev/null | sort | uniq | head -12
echo "--- child-144 g2m check vs P144B"
[ -s reports/val/p144b/submission.csv ] && [ -s reports/val/c144/submission.csv ] && \
  $PY scripts/genchild_check.py reports/val/c144 reports/val/p144b c144 g2m enveda-exp002-c144-icegl514-g2m 1 --lists-advisory
echo "--- P144B format"
$PY - <<'EOF'
import pandas as pd
for t in ('p144b', 'c144'):
    try:
        s = pd.read_csv(f'reports/val/{t}/submission.csv', dtype=str, keep_default_na=False)
        L = s.smiles.str.split(';')
        print(t, list(s.columns), len(s), s.molecule_id.nunique(), 'len', L.map(len).min(), L.map(len).max(),
              'real lists', int((s.smiles != 'CCO').sum()))
    except Exception as e:
        print(t, 'ERR', e)
EOF
