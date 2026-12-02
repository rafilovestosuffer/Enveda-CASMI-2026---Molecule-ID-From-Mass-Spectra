import sys, glob; sys.stdout.reconfigure(encoding='utf-8')
import pandas as pd
d=pd.read_csv(glob.glob(sys.argv[1]+'/*publicleaderboard*.csv')[0],encoding='utf-8-sig')
d=d.sort_values('Score',ascending=False).reset_index(drop=True); d['pos']=d.index+1
for u in sys.argv[2:]:
    m=d[d.TeamMemberUserNames.fillna('').str.split(',').apply(lambda L: u.lower() in [x.strip().lower() for x in L])]
    if len(m)==0: print(u,'NOT ON LB'); continue
    r=m.iloc[0]; print(f"{u:22s} team={r.TeamName!s:30.30s} score={r.Score} rank={r.Rank} subs={r.SubmissionCount} last={r.LastSubmissionDate} members={r.TeamMemberUserNames}")
