"""Read the F2 leak stress test (README section "Leak stress test").

Applies the full run's trained models (base / F2 / F12) to the held-out rows with the env columns replaced by each
stress regime (r0 / t70 / t50) and reports MRR, paired bootstrap deltas vs base, and the pre-registered label.

usage: python stress_eval.py <full-run dir> <stress dir> <out json>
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

full, sdir, out = sys.argv[1:4]
r = pd.read_parquet(os.path.join(full, "rows.parquet"))
codes = json.loads(open(os.path.join(full, "analog_src", "analog_ranker3.txt")).read()
                   .split("pandas_categorical:")[1].strip())[0]
r["path_code"] = pd.Categorical(r.path_code.astype(object), categories=codes)
pos = r.groupby("query").label.transform("max") == 1
ev = r[r.held & pos].copy()
st = pd.read_parquet(os.path.join(sdir, "stress_rows.parquet"))
m = ev.merge(st, on=["query", "ik14"], how="left", validate="one_to_one")
res = dict(n_eval_rows=len(ev), rows_matched=int(m.env_mean_r0.notna().sum() + (m.env_mean.isna() & m.env_mean_r0.isna()).sum()),
           queries_missing=int(m.groupby("query").env_n0_r0.apply(lambda s: s.isna().all()).sum()))
res["r0_equals_full_run"] = {c: bool(np.allclose(m[c], m[c + "_r0"], equal_nan=True)) for c in K.F2}
models = {n: lgb.Booster(model_file=os.path.join(full, f"analog_ranker_{n}.txt")) for n in ["base", "F2", "F12"]}
rng = np.random.default_rng(K.SEED)


def mrr_per_query(df, pred):
    df = df.assign(_p=pred)
    return pd.Series({q: 1.0 / K.rank_of_pos(g._p.to_numpy(), g.label.to_numpy()) for q, g in df.groupby("query", sort=False)})


base_rr = mrr_per_query(m, models["base"].predict(m[K.FEATS19]))
res["base_mrr"] = float(base_rr.mean())
for tag in ["r0", "t70", "t50"]:
    d = m.copy()
    for c in K.F2:
        d[c] = d[c + "_" + tag]
    res[tag] = {}
    for n in ["F2", "F12"]:
        feats = K.VARIANTS[n]
        rr = mrr_per_query(d, models[n].predict(d[feats]))
        delta = (rr - base_rr.loc[rr.index]).to_numpy()
        lo, hi = K.boot_ci(delta, rng)
        res[tag][n] = dict(mrr=float(rr.mean()), delta_vs_base=float(delta.mean()), ci95=[lo, hi])
stq = pd.read_csv(os.path.join(sdir, "stress_queries.csv"))
for c in [c for c in stq.columns if c.startswith("n_removed_")]:
    res[c + "_median"] = float(stq[c].median())
t = res["t70"]["F12"]
res["label"] = "family-dependent" if (t["delta_vs_base"] < 0.034 or t["ci95"][0] <= 0) else "robust to t70"
json.dump(res, open(out, "w"), indent=1)
print(json.dumps(res, indent=1))
