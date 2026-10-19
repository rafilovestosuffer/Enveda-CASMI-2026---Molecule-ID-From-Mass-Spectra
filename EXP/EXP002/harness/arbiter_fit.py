"""expA96 deployable model: the pre-registered arbiter (same features, same LogisticRegression(C=1.0) on standardized
features) refit on ALL rows of the four production-lineage NPX panels, saved as plain numbers for the child-032 cell.

    .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_fit.py

Writes EXP/EXP002/children/child-032/arbiter_model.json (feature order, scaler mean / scale, coefficients, intercept,
DELTA 0.10) and tmp/arbiter/fit_rows.parquet + tmp/arbiter/fit_lists.json (label-derived, tmp only) for the parity check.
The out-of-fold evaluation that passed the rule is in reports/val/arbiter_study.json; this refit is the usual
train-on-all step, its in-sample numbers are not evidence.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import arbiter_study as A  # noqa: E402

OUT = Path(os.environ.get("ARB_MODEL_OUT", ROOT / "EXP/EXP002/children/child-032/arbiter_model.json"))
SFX = "" if A.BASE_VARIANT == "e1all_lock" else f"_{A.BASE_VARIANT}"   # expA99: the child-033 refit (c027r base)
TAG = os.environ.get("ARB_TAG")    # 17 Oct: optional panel tag (genD -> child-042 refit on the config-D dumps)
PANELS = A.PANELS_TAGGED[TAG] if TAG else A.PANELS
if TAG:
    SFX += f"_{TAG}"
    _orig_stack = A.run_stack     # own cache-file prefix for the tagged panels (same panel names as the A dumps)
    A.run_stack = lambda data, fp, tag, mode: _orig_stack(data, fp, f"{TAG}_" + tag, mode)


def main():
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    frames, lists = [], {}
    for name, panel, c3 in PANELS:
        df, L, _ = A.panel_rows(name, panel, c3)
        frames.append(df)
        lists[name] = {m: dict(final=v["final"], cand=v["cand"], fkey=v["fkey"]) for m, v in L.items()}
    df = pd.concat(frames, ignore_index=True)
    X = df[A.FEATS].to_numpy(dtype=float)
    y = df["y"].to_numpy(dtype=int)
    sc = StandardScaler().fit(X)
    lr = LogisticRegression(C=1.0, max_iter=2000).fit(sc.transform(X), y)
    model = dict(rule=f"expA96 primary arbiter, refit on all 4 NPX panels (17 Oct 2026), base {A.BASE_VARIANT}" + (f", panels {TAG}" if TAG else ""), feats=list(A.FEATS),
                 mean=[float(x) for x in sc.mean_], scale=[float(x) for x in sc.scale_],
                 coef=[float(x) for x in lr.coef_[0]], intercept=float(lr.intercept_[0]), delta=0.10,
                 heads=list(A.HEADS), rows=int(len(df)), panels=[p[1] for p in PANELS] if TAG else [p[0] for p in A.PANELS])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(model, indent=1))
    tmp = ROOT / "tmp/arbiter"
    tmp.mkdir(parents=True, exist_ok=True)
    df.to_parquet(tmp / f"fit_rows{SFX}.parquet", index=False)
    (tmp / f"fit_lists{SFX}.json").write_text(json.dumps(lists))
    top = sorted(zip(A.FEATS, lr.coef_[0]), key=lambda t: -abs(t[1]))[:8]
    print(json.dumps(dict(rows=len(df), positives=int(y.sum()), top_coefficients=[(f, round(float(c), 3)) for f, c in top]), indent=1))


if __name__ == "__main__":
    main()
