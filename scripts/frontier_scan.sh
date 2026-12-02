#!/usr/bin/env bash
# Daily frontier scan (D-2026-12-02-07; audit problem 1: the 0.515-0.518 lines went unnoticed for ~2 days).
# Official CLI only. Downloads the public LB into tmp/lb_scan_<UTC stamp>/, prints the medal lines, our rank, the team bests of
# the watched authors, and the public kernels run in the last 36 h. Read-only: never pulls, pushes or submits.
# usage: bash scripts/frontier_scan.sh [extra_author ...]
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37 || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
C=enveda-CASMI26-molecule-id-mass-spectra
D=tmp/lb_scan_$(date -u +%Y%m%dT%H%M)
mkdir -p "$D"
timeout 300 kaggle competitions leaderboard -c $C -d -p "$D" >/dev/null 2>&1
(cd "$D" && unzip -o -q ./*.zip 2>/dev/null)
timeout 120 kaggle kernels list --competition $C --sort-by dateRun --page-size 100 --csv 2>/dev/null | sed -n '/^ref,/,$p' > "$D/kernels_date.csv"
python - "$D" dennis6886 kozykappa alexchilton josepedrosolano shalukumari456 adityaraj0612 dfenglei "$@" <<'EOF'
import sys, glob, datetime as dt
import pandas as pd
d = pd.read_csv(glob.glob(sys.argv[1] + '/*publicleaderboard*.csv')[0], encoding='utf-8-sig')
d = d.sort_values('Score', ascending=False).reset_index(drop=True)
n = len(d)
print(f'teams {n}  leader {d.Score.iloc[0]:.3f}')
for name, r in (('gold rank 22', 22), ('silver ~top 5%', max(1, round(0.05 * n))), ('bronze ~top 10%', max(1, round(0.10 * n)))):
    print(f'{name:16s} rank {r:5d}  score {d.Score.iloc[r - 1]:.3f}')
for s in (0.513, 0.514, 0.515, 0.516, 0.517, 0.518, 0.520, 0.525, 0.530):
    print(f'  teams >= {s:.3f}: {(d.Score >= s - 1e-9).sum()}')
ours = d[d.TeamMemberUserNames.fillna('').str.contains('rafiurrahman01')]
if len(ours):
    print(f'OURS score {ours.Score.iloc[0]} rank {ours.Rank.iloc[0]}')
for u in sys.argv[2:]:
    m = d[d.TeamMemberUserNames.fillna('').str.lower().str.split(',').apply(lambda L: u.lower() in [x.strip() for x in L])]
    print(f'{u:18s} ' + ('NOT ON LB' if not len(m) else f'score {m.Score.iloc[0]} rank {m.Rank.iloc[0]} last {m.LastSubmissionDate.iloc[0]}'))
k = pd.read_csv(sys.argv[1] + '/kernels_date.csv')
k['lastRunTime'] = pd.to_datetime(k.lastRunTime, errors='coerce')
cut = pd.Timestamp.utcnow().tz_localize(None) - pd.Timedelta(hours=36)
print('\npublic kernels run in the last 36 h:')
for _, r in k[k.lastRunTime >= cut].iterrows():
    print(f'  {r.lastRunTime:%m-%d %H:%M}  {r.ref}  votes {r.totalVotes}')
EOF
