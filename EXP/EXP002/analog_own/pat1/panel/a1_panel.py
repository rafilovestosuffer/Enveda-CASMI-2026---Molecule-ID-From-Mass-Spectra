"""Stream A step 1: top-1 precision of the analog channel on the expA238 held-out panel (both rankers).

Input: E:/runs/enveda/expA238_v3/rows.parquet (all candidate rows, train + held-out queries, with labels and
orig_pred), expA238 own model, queries.csv. Output: wf4/a1_*.csv + printed tables.
"""
import json
import sys

import lightgbm as lgb
import numpy as np
import pandas as pd

WT = r"C:/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37"
OUT = __import__("os").path.dirname(__import__("os").path.abspath(__file__))
ORIG = WT + "/tmp/nb1203/koz520_files/analog_ranker3.txt"
OWN = WT + "/EXP/EXP002/analog_own/expA238/analog_ranker_own.txt"

rows = pd.read_parquet("E:/runs/enveda/expA238_v3/rows.parquet")
q = pd.read_csv(WT + "/EXP/EXP002/analog_own/expA238/run_v3/queries.csv")
codes = json.loads(open(ORIG).read().split("pandas_categorical:")[1].strip())[0]
rows["path_code"] = pd.Categorical(rows.path_code.astype(object), categories=codes)
own = lgb.Booster(model_file=OWN)
orig = lgb.Booster(model_file=ORIG)
F = own.feature_name()
assert F == orig.feature_name()
h = rows[rows.held].copy()
h["own_pred"] = own.predict(h[F])
chk = orig.predict(h[F])
print("orig_pred reproduces:", float(np.abs(chk - h.orig_pred).max()))

per = []
for qk, g in h.groupby("query", sort=False):
    d = dict(query=qk, n=len(g), has_pos=int(g.label.max()), is_np=bool(g.is_np.iloc[0]), n_nb=int(g.n_nb.max()),
             q_best_sc=float(g.q_best_sc.iloc[0]), has_fp=bool(g.has_fp.iloc[0]))
    for m in ("own_pred", "orig_pred"):
        s = g.sort_values(m, ascending=False, kind="mergesort")
        p = s[m].to_numpy()
        lab = s.label.to_numpy()
        t = m.split("_")[0]
        d[f"{t}_top"] = float(p[0])
        d[f"{t}_gap"] = float(p[0] - p[1]) if len(p) > 1 else np.nan
        d[f"{t}_hit1"] = int(lab[0] == 1)
        d[f"{t}_hit3"] = int(lab[:3].max() == 1)
        d[f"{t}_top_maxsc"] = float(s.max_sc.iloc[0])
        d[f"{t}_top_nnb"] = int(s.n_nb.iloc[0])
        d[f"{t}_top_steps"] = int(s.min_steps.iloc[0])
        d[f"{t}_top_path"] = str(s.path_code.iloc[0])
        if lab.max() == 1:
            pp = p[lab == 1][0]
            d[f"{t}_rank"] = 1 + int((p > pp).sum())
        else:
            d[f"{t}_rank"] = np.nan
    per.append(d)
per = pd.DataFrame(per)
per.to_csv(OUT + "/a1_per_query.csv", index=False)

print("held-out queries with candidates:", len(per), " with truth among candidates:", int(per.has_pos.sum()),
      " np:", int(per.is_np.sum()))
qs = q[q.held]
print("held-out queries in queries.csv:", len(qs), qs.status.value_counts().to_dict())


def tab(df, col, bins, t):
    c = pd.cut(df[col], bins)
    g = df.groupby(c, observed=True)
    return pd.DataFrame(dict(n=g.size(), hit1=g[f"{t}_hit1"].mean(), hit1_n=g[f"{t}_hit1"].sum(),
                             hit3=g[f"{t}_hit3"].mean(), pos=g.has_pos.mean()))


for t in ("own", "orig"):
    print(f"\n==== ranker {t}: overall top-1 precision {per[f'{t}_hit1'].mean():.4f} "
          f"({per[f'{t}_hit1'].sum()}/{len(per)}); top-3 {per[f'{t}_hit3'].mean():.4f}; "
          f"top-1 given truth among cands {per[per.has_pos == 1][f'{t}_hit1'].mean():.4f}")
    qq = np.unique(np.quantile(per[f"{t}_top"], np.linspace(0, 1, 11)))
    qq[0] -= 1e-9
    qq[-1] += 1e-9
    print("-- by top ranker score (deciles)")
    print(tab(per, f"{t}_top", qq, t).round(3).to_string())
    print("-- by top ranker score (fixed thresholds, cumulative >= x)")
    for x in (-1, 0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4):
        s = per[per[f"{t}_top"] >= x]
        if len(s):
            print(f"  pred>={x:>4}: n={len(s):5d} prec1={s[f'{t}_hit1'].mean():.3f} prec3={s[f'{t}_hit3'].mean():.3f}"
                  f" np_n={int(s.is_np.sum())} np_prec1={s[s.is_np][f'{t}_hit1'].mean() if s.is_np.any() else float('nan'):.3f}")
    print("-- by gap top1-top2")
    gq = np.unique(np.quantile(per[f"{t}_gap"].dropna(), np.linspace(0, 1, 6)))
    gq[0] -= 1e-9
    gq[-1] += 1e-9
    print(tab(per.dropna(subset=[f"{t}_gap"]), f"{t}_gap", gq, t).round(3).to_string())
    print("-- by top candidate's max_sc")
    print(tab(per, f"{t}_top_maxsc", [0.49, 0.6, 0.7, 0.8, 0.9, 1.01], t).round(3).to_string())
    print("-- by query n_nb")
    print(tab(per, "n_nb", [0, 1, 2, 4, 8], t).round(3).to_string())
    print("-- by top candidate steps")
    print(tab(per, f"{t}_top_steps", [0, 1, 2, 3, 9], t).round(3).to_string())
    print("-- np subset")
    s = per[per.is_np]
    print(f"  n={len(s)} prec1={s[f'{t}_hit1'].mean():.3f} pos={s.has_pos.mean():.3f}")
    print("-- top path codes (n >= 30)")
    g = per.groupby(f"{t}_top_path")
    pc = pd.DataFrame(dict(n=g.size(), prec1=g[f"{t}_hit1"].mean())).query("n >= 30").sort_values("n", ascending=False)
    print(pc.round(3).to_string())

# agreement between rankers
agree = per.own_hit1.eq(per.orig_hit1)
print("\nown vs orig top-1 hit agreement:", float(agree.mean()))
both = per[(per.own_top >= 1.0) & (per.orig_top >= 1.0)]
print("both top >= 1:", len(both), both.own_hit1.mean())
