#!/usr/bin/env bash
# D-2026-11-28-05 (28 Nov 2026): gate for probe P126G2 (p126g with GLACIER weight 2.0; commit pushed early on rhrh).
# Waits for probe P126G's public score; only if 0.025 <= P126G <= 0.028 (D-2026-11-28-01: P126A 0.021 + 0.004..0.007) hands
# P126G2 to p126_push.sh (sees the existing version, waits COMPLETE, checks the wide tier + 'glacier term >= 10/12', then
# fork_chain_rhrh.sh format check + queue line). Otherwise P126G2 is not queued. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84
KS=$WT/scripts/kpush_safe.sh; PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) p126g2: $*" | tee -a "$LOG"; }
sc=""
for i in $(seq 1 288); do   # up to 48 h, every 10 min
  sc=$(KS_ALL=1 bash $KS 200 kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | \
       PYTHONIOENCODING=utf-8 $PY -c "
import sys, csv
rows = [x for x in csv.reader(sys.stdin) if len(x) >= 6 and x[0].isdigit() and x[3].startswith('exp002 PROBE P126G ')]
st = [x[4] for x in rows]
done = [x for x in rows if 'COMPLETE' in x[4] and x[5]]
print(f'SCORE {max(float(x[5]) for x in done)}' if done else ('ERROR' if st and all('ERROR' in t for t in st) else ('WAIT' if st else 'NONE')))
" 2>/dev/null)
  [ $((i % 18)) -eq 1 ] && say "P126G: ${sc:-?}"
  case "$sc" in SCORE*|ERROR) break ;; esac
  sleep 600
done
case "$sc" in
  SCORE*) v=${sc#SCORE }
          if $PY -c "import sys; v = float('$v'); sys.exit(0 if 0.025 - 1e-9 <= v <= 0.028 + 1e-9 else 1)"; then
            say "P126G $v in the weak band: P126G2 goes to p126_push.sh"
            export EXTRA_PAT='glacier term 1[0-2]/12 molecules'
            exec bash $WT/scripts/p126_push.sh probe p126g2 enveda-exp002-p126g2-vnewglacier
          fi
          say "P126G $v outside 0.025-0.028: P126G2 NOT queued (D-2026-11-28-05)"; exit 5 ;;
  *) say "P126G no score (${sc:-?}): P126G2 NOT queued"; exit 6 ;;
esac
