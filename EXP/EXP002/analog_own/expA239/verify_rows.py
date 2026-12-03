"""Check expA239 rows against expA238 rows: same (query, ik14) set and identical FEATS19 / label / orig_pred.

usage: python verify_rows.py <expA239 rows.parquet> [<expA238 rows.parquet>]
"""
import sys

import numpy as np
import pandas as pd

FEATS19 = ["n_nb", "max_sc", "sum_sc", "min_rank", "max_nm", "min_steps", "n_alt", "frag", "frag_rank",
           "frag_gap", "n_cands", "path_code", "q_best_sc", "sc_gap", "atoms", "fp_ab_z", "fp_ab_rank",
           "fp_f0_z", "fp_f0_rank"]
new = pd.read_parquet(sys.argv[1])
old = pd.read_parquet(sys.argv[2] if len(sys.argv) > 2 else r"E:\runs\enveda\expA238_v3\rows.parquet")
old = old[old["query"].isin(set(new["query"]))]
print("rows new", len(new), "old (same queries)", len(old), "queries", new["query"].nunique(), old["query"].nunique())
m = old.merge(new, on=["query", "ik14"], how="outer", suffixes=("_o", "_n"), indicator=True)
print(m["_merge"].value_counts().to_dict())
b = m[m["_merge"] == "both"]
for c in FEATS19 + ["label", "orig_pred", "held"]:
    a, n = b[c + "_o"], b[c + "_n"]
    if a.dtype == object or c == "path_code":
        diff = int((a.astype(str) != n.astype(str)).sum())
    else:
        diff = int((~(np.isclose(a.astype(float), n.astype(float), rtol=1e-6, atol=1e-9, equal_nan=True))).sum())
    if diff:
        print("DIFF", c, diff)
print("done")
