#!/usr/bin/env bash
# p126g race (28 Nov 2026, D-2026-11-28-01): the rhrh probe v2 sat QUEUED 1 h+ in the Kaggle GPU queue, so an identical
# twin (same code cells) was pushed on account 1 (rafiurrahman01/enveda-exp002-p126g1-vnewglacier). Whichever commit
# completes first is used:
#   rhrh first   -> the existing chain p126g (p126_push.sh -> fork_chain_rhrh.sh) checks and queues it; this script
#                   deletes the twin kernel and exits.
#   twin first   -> this script stops chain p126g (kills its processes, writes p126g.done), deletes the rhrh kernel,
#                   runs the same probe checks (> 50 kept, > 40 re-ordered, 'neural rerank 12/12', 'glacier term >= 10/12')
#                   and fork_chain_rhrh.sh's format check, then appends the queue line for the twin (account 1 submits).
# Never submits. One queue line at most (checks the queue / submit log for both slugs first).
#   usage: bash p126g_race.sh <pid of chain p126g run_chain.sh>
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/gold-score-improvement-1d2a84
KS=$WT/scripts/kpush_safe.sh; PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
A=rhrhrhrhrh/enveda-exp002-p126g-vnewglacier; B=rafiurrahman01/enveda-exp002-p126g1-vnewglacier
BD=$WT/EXP/EXP002/kernels/enveda-exp002-p126g1-vnewglacier; Q=reports/submit_queue.txt; LOG=reports/post_reset_push.log
CHAIN_PID=${1:-}
say() { echo "$(date -u +%FT%TZ) p126g-race: $*" | tee -a "$LOG"; }
queued() { grep -q -e "^$A|" -e "^$B|" "$Q" 2>/dev/null || grep -q -e "SUBMITTED $A " -e "SUBMITTED $B " reports/daily_submit.log 2>/dev/null; }
kill_tree() {   # MSYS pid and all its descendants, Windows side included
  local p=$1 c
  for c in $(ps -ef 2>/dev/null | awk -v pp="$p" '$3 == pp {print $2}'); do kill_tree "$c"; done
  local wp; wp=$(cat "/proc/$p/winpid" 2>/dev/null); kill -9 "$p" 2>/dev/null; [ -n "$wp" ] && taskkill //F //T //PID "$wp" >/dev/null 2>&1
}
for i in $(seq 1 150); do   # up to 5 h
  sa=$(bash $KS 120 bash scripts/kg_rhrh.sh kernels status "$A" 2>&1 | tail -1)
  sb=$(bash $KS 120 kaggle kernels status "$B" 2>&1 | tail -1)
  [ $((i % 15)) -eq 1 ] && say "rhrh: ${sa##*status } | acct1: ${sb##*status }"
  case "$sa" in *COMPLETE*)
    say "rhrh commit COMPLETE first: chain p126g queues it; deleting the twin"
    bash $KS 120 kaggle kernels delete "$B" -y >/dev/null 2>&1; exit 0 ;; esac
  case "$sb" in *COMPLETE*) break ;; *ERROR*|*CANCEL*)
    say "twin ended ${sb##*status } (rhrh path continues)"; exit 2 ;; esac
  sleep 120
done
case "$sb" in *COMPLETE*) ;; *) say "no commit complete in 5 h"; exit 3 ;; esac
say "twin commit COMPLETE first: stopping chain p126g and deleting the rhrh kernel"
[ -n "$CHAIN_PID" ] && kill_tree "$CHAIN_PID"
date -u > tmp/chains/p126g.done
bash $KS 120 bash scripts/kg_rhrh.sh kernels delete "$A" -y >/dev/null 2>&1
if queued; then say "already queued or submitted: nothing to do"; exit 0; fi
D=$WT/reports/val/p126g1; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 bash $KS 900 kaggle kernels output "$B" -p "$D" --file-pattern '(^submission[.]csv$|^vt_lists[.]json$|[.]log$)' -o >/dev/null 2>&1
  [ -s "$D/submission.csv" ] && [ -s "$D/vt_lists.json" ] && break
  sleep 120
done
chk=$(PYTHONIOENCODING=utf-8 $PY - "$D" enveda-exp002-p126g1-vnewglacier <<'EOF'
import json, re, sys
import pandas as pd
d, slug = sys.argv[1], sys.argv[2]
bad = []; info = ''
try:
    v = json.load(open(f'{d}/vt_lists.json'))
    n = [len(r.get('smiles') or []) for r in v.values()]; sn = [len(r.get('sn') or []) for r in v.values()]
    if not n or max(n) <= 50: bad.append(f'max kept {max(n) if n else 0} <= 50')
    if not sn or max(sn) <= 40: bad.append(f'max re-ordered {max(sn) if sn else 0} <= 40')
    log = open(f'{d}/{slug}.log', encoding='utf-8', errors='replace').read()
    if 'neural rerank 12/12' not in log: bad.append('no "neural rerank 12/12"')
    if not re.search(r'glacier term 1[0-2]/12 molecules', log): bad.append('no "glacier term >= 10/12"')
    rd = lambda f: pd.read_csv(f, dtype=str, keep_default_na=False)
    s = rd(f'{d}/submission.csv'); ss = rd('data/raw/sample_submission.csv')
    if list(s.columns) != ['molecule_id', 'smiles']: bad.append(f'columns {list(s.columns)}')
    if len(s) != 400 or s.molecule_id.nunique() != 400: bad.append(f'rows {len(s)}')
    if s.molecule_id.tolist() != ss.molecule_id.tolist(): bad.append('molecule order differs from sample_submission')
    L = s.smiles.str.split(';')
    if L.map(len).min() < 1 or L.map(len).max() > 25: bad.append('list length')
    info = f'molecules {len(n)}, kept max {max(n) if n else 0}, re-ordered max {max(sn) if sn else 0}'
except Exception as e:
    bad.append(repr(e)[:200])
print(('OK ' if not bad else 'BAD ' + '; '.join(bad) + ' | ') + info)
EOF
)
say "twin checks: $chk"
case "$chk" in OK*) ;; *) say "twin NOT queued"; exit 4 ;; esac
if queued; then say "already queued or submitted: nothing to do"; exit 0; fi
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_p126g1" 2>/dev/null
echo "$B|1|$D/submission.csv|$(cat "$BD/message.txt")" >> "$Q"
say "queued $B v1"
