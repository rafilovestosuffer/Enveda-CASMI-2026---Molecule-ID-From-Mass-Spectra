"""Descriptive 5-seed check (README amendment): base vs F1 / F2 / F12 retrained with 5 seed pairs on the full-run rows.

usage: python seed_check.py <expA239 rows.parquet> <out json>
"""
import json
import os
import sys

import lightgbm as lgb
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import expa239_kernel as K  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
SEEDS = [(3, 2), (11, 12), (21, 22), (31, 32), (41, 42)]
r = pd.read_parquet(sys.argv[1])
codes = json.loads(open(os.path.join(ROOT, "tmp", "nb1203", "koz520_files", "analog_ranker3.txt")).read()
                   .split("pandas_categorical:")[1].strip())[0]
r["path_code"] = pd.Categorical(r.path_code.astype(object), categories=codes)
pos = r.groupby("query").label.transform("max") == 1
tr = r[~r.held & pos].sort_values("query", kind="mergesort")
ev = r[r.held & pos].copy()
grp = tr.groupby("query", sort=False).size().to_numpy()
qid = ev["query"].to_numpy()
res = {}
for name, feats in K.VARIANTS.items():
    res[name] = []
    for bs, fs in SEEDS:
        p = dict(K.PARAMS, bagging_seed=bs, feature_fraction_seed=fs)
        m = lgb.train(p, lgb.Dataset(tr[feats], label=tr.label.to_numpy(), group=grp), K.NUM_ROUNDS)
        ev["p"] = m.predict(ev[feats])
        rr = [1.0 / K.rank_of_pos(g.p.to_numpy(), g.label.to_numpy()) for _, g in ev.groupby("query", sort=False)]
        res[name].append(float(np.mean(rr)))
        print(name, (bs, fs), res[name][-1], flush=True)
summ = {n: dict(mrr=v, mean=float(np.mean(v)), sd=float(np.std(v, ddof=1))) for n, v in res.items()}
for n in ["F1", "F2", "F12"]:
    d = np.array(res[n]) - np.array(res["base"])
    summ[n]["paired_delta_by_seed"] = d.tolist()
    summ[n]["mean_delta"] = float(d.mean())
summ["lightgbm"] = lgb.__version__
summ["fragile_flag_F12"] = summ["F12"]["mean_delta"] < 0.005
json.dump(summ, open(sys.argv[2], "w"), indent=1)
print(json.dumps({n: (summ[n]["mean"], summ[n].get("mean_delta")) for n in K.VARIANTS}, indent=1))
