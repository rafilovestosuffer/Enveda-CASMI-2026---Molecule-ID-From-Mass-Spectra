"""Exact-reproduction re-evaluation of expA239 (README amendment (b)).

Replaces FEATS19 / orig_pred / label / held of the expA239 rows with the expA238 values (join on query, ik14), then
runs expa239_kernel.train_eval unchanged (four models, same params, bootstrap) into <out_dir>.

usage: python reeval_exact.py <expA239 rows.parquet> <out_dir> [<expA238 rows.parquet>]
"""
import json
import os
import shutil
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
import expa239_kernel as K  # noqa: E402

new = pd.read_parquet(sys.argv[1])
out = sys.argv[2]
old = pd.read_parquet(sys.argv[3] if len(sys.argv) > 3 else r"E:\runs\enveda\expA238_v3\rows.parquet")
old = old[old["query"].isin(set(new["query"]))]
keep = ["query", "ik14"] + K.F1 + K.F2 + ["is_np"]
m = old[["query", "ik14", "held", "has_fp", "label", "orig_pred"] + K.FEATS19].merge(
    new[keep], on=["query", "ik14"], how="inner", validate="one_to_one")
info = dict(rows_new=len(new), rows_old_same_queries=len(old), rows_joined=len(m))
assert len(m) == len(new) == len(old), info
os.makedirs(out, exist_ok=True)
mp = os.path.join(out, "analog_ranker3.txt")
shutil.copy(os.path.join(ROOT, "tmp", "nb1203", "koz520_files", "analog_ranker3.txt"), mp)
K.WORK = out
import lightgbm as lgb  # noqa: E402
res = K.train_eval(m, mp, out)
res["join"] = info
res["lightgbm_local"] = lgb.__version__
json.dump(res, open(os.path.join(out, "reading_exact.json"), "w"), indent=1, default=str)
print(json.dumps({k: res.get(k) for k in ["base", "F1", "F2", "F12", "base_reproduces_expA238", "verdict", "join"]},
                 indent=1, default=str))
