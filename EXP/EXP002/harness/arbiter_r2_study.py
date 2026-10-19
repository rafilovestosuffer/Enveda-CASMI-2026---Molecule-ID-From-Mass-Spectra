"""expA100: rank-2 hedge on top of the class-aware arbiter (child-033 lineage: c027r base). CPU replay, aggregates only.

    ARB_BASE_VARIANT=c027r .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_r2_study.py

PRE-REGISTERED 17 Oct 2026 ~08:55 UTC, before any number of this variant. Same rows, features, model, folds and
out-of-fold probabilities as harness/arbiter_study.py (expA99 when ARB_BASE_VARIANT=c027r). Policy:
  arb      the expA99 arbiter (DELTA 0.10): rank-1 switch, rest keeps the base order
  arb_r2   arb, then H2 = the highest-probability candidate among the heads OTHER than the new rank 1; if H2 is not
           already at rank 2 and its out-of-fold probability is >= 0.20 (fixed, not tuned), H2 moves to rank 2 (its
           other occurrence removed, cut to 25)
RULE: arb_r2 is a candidate iff, versus arb, NPX lib and nospece2 deltas >= -0.003, the equal-mix pooled delta (four
panels, weight 1/4 each) > 0, and at least one of NPX dbdrop / class-3 sim has a paired CI low > 0.
Output reports/val/arbiter_r2_study_<base>.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arbiter_study as A  # noqa: E402
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402

P2 = 0.20


def policies(df, lists, key):
    out = {}
    for name, sub in df.groupby("panel", sort=False):
        L = lists[name]
        rr = {"base": [], "arb": [], "arb_r2": []}
        by = {m: g.sort_values("prob", ascending=False) for m, g in sub.groupby("mid")}
        for m, v in L.items():
            t = v["truth"]

            def rr_of(lst):
                return next((1.0 / i for i, s in enumerate(lst[:25], 1) if key(s) == t), 0.0)
            base = v["final"]
            rr["base"].append(rr_of(base))
            new = base
            g = by.get(m)
            if g is not None and len(g) and v["fkey"] is not None:
                b = g.iloc[0]
                pf = float(g[g.is_F == 1].prob.iloc[0]) if (g.is_F == 1).any() else 0.0
                if b["ckey"] != v["fkey"] and b["prob"] - pf > 0.10:
                    new = ([v["cand"][b["ckey"]]] + [s for s in base if key(s) != b["ckey"]])[:25]
            rr["arb"].append(rr_of(new))
            new2 = new
            if g is not None and len(g) and new:
                k1 = key(new[0])
                rest = g[g.ckey != k1]
                if len(rest):
                    h2 = rest.iloc[0]
                    if h2["prob"] >= P2 and (len(new) < 2 or key(new[1]) != h2["ckey"]):
                        s2 = v["cand"][h2["ckey"]]
                        tail = [s for s in new[1:] if key(s) != h2["ckey"]]
                        new2 = ([new[0], s2] + tail)[:25]
            rr["arb_r2"].append(rr_of(new2))
        out[name] = {k: np.asarray(x) for k, x in rr.items()}
    return out


def main():
    frames, lists, key = [], {}, None
    for name, panel, c3 in A.PANELS:
        df, L, key = A.panel_rows(name, panel, c3)
        frames.append(df); lists[name] = L
    df = pd.concat(frames, ignore_index=True)
    df["prob"] = A.oof_probs(df)
    rr = policies(df, lists, key)
    per = {}
    for name, v in rr.items():
        r = dict(mrr={k: float(x.mean()) for k, x in v.items()})
        for a, b in (("arb_r2", "arb"), ("arb", "base"), ("arb_r2", "base")):
            d, lo, hi = PR.H.bootstrap_delta(v[a], v[b])
            r[f"{a}_vs_{b}"] = dict(delta=d, ci=[lo, hi], wins=int((v[a] > v[b]).sum()), losses=int((v[a] < v[b]).sum()))
        per[name] = r
    d = {n: per[n]["arb_r2_vs_arb"] for n in per}
    pooled = float(np.mean([d[n]["delta"] for n in ("npx-lib", "nospece2", "npx-dbdrop", "npx-class3")]))
    ok = bool(d["npx-lib"]["delta"] >= -0.003 and d["nospece2"]["delta"] >= -0.003 and pooled > 0
              and (d["npx-dbdrop"]["ci"][0] > 0 or d["npx-class3"]["ci"][0] > 0))
    out = dict(rule="expA100 pre-registered 17 Oct 2026 (docstring)", base=A.BASE_VARIANT, p2=P2, per_panel=per,
               pooled_equal_arb_r2_vs_arb=pooled, candidate=ok)
    dest = S.VAL / f"arbiter_r2_study_{A.BASE_VARIANT}.json"
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(dict(candidate=ok, pooled=round(pooled, 4), **{n: (round(v["delta"], 4), [round(c, 4) for c in v["ci"]])
                                                                    for n, v in d.items()}), indent=1))


if __name__ == "__main__":
    main()
