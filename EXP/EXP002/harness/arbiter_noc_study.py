"""expA105: "no-PubChem-switch" arbiter, child-027 base. CPU replay, aggregates only.

    ARB_BASE_VARIANT=c027r .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_noc_study.py

PRE-REGISTERED 17 Oct 2026 ~10:40 UTC, before any number of this variant and before any 17 Oct probe score.
Why (expA104 switch decomposition, reports/val/arbiter_popfree_study_c027r.json): the expA99 arbiter's gains come from
two mechanisms. (a) Switching to the PubChem top-1 (C head): 78 NPX dbdrop wins, but 0 wins / 2 losses on nospece2, and
the NPX truths are famous (expA103), so this part is fame-inflated. (b) Reverting to the pre-fusion / generated head
(P / G / F2 that are pool or generated structures): all 38 class-3 wins and the in-pool wins; engine 1's ranking has no
popularity term, so this part is fame-independent.
Variant: the SAME rows, features, model, folds and DELTA 0.10 as expA99 (harness/arbiter_study.py, ARB_BASE_VARIANT
=c027r), but the rank-1 switch may only go to a candidate that is NOT in the PubChem list (rk_pc > 25, i.e. a pool or
generated structure; the PubChem channel only holds structures outside the pool). The best eligible candidate by
out-of-fold probability replaces F if its probability exceeds F's by more than DELTA.
RULE: candidate iff, vs c027r, NPX lib >= -0.003, nospece2 >= -0.003, NPX dbdrop >= -0.003 (this variant gives up the
PubChem mechanism by design) and class-3 sim CI low > 0.
Use: chosen over the full arbiter (child-033 / child-035) only if the 17 Oct probes say the PubChem mechanism does not
transfer (pclock - final <= 0 public molecules) while the generated mechanism does (genlock - final >= +2), or if the
arbiter children's public scores fall below child-027; then child-038 = child-033 with this switch filter (same model
file). Not queued now.
Output: reports/val/arbiter_noc_study_c027r.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arbiter_study as AS  # noqa: E402
import arbiter_popfree_study as PF  # noqa: E402
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402

DELTA = 0.10
PC_MAX_RANK = 25


def policy_rr_noc(df, lists, key, delta):
    out = {}
    for name, sub in df.groupby("panel", sort=False):
        L = lists[name]
        elig = sub[(sub.rk_pc > PC_MAX_RANK) | (sub.is_F == 1)]
        best = elig[elig.is_F == 0].sort_values("prob", ascending=False).groupby("mid").head(1).set_index("mid")
        pf = sub[sub.is_F == 1].set_index("mid")["prob"]
        rr = {"base": [], "arb": []}
        n_sw = {"win": 0, "loss": 0, "both_wrong": 0}
        for m, v in L.items():
            t = v["truth"]

            def rr_of(lst):
                return next((1.0 / i for i, s in enumerate(lst[:25], 1) if key(s) == t), 0.0)
            rr["base"].append(rr_of(v["final"]))
            new = v["final"]
            if m in best.index and v["fkey"] is not None:
                b = best.loc[m]
                if b["ckey"] != v["fkey"] and b["prob"] - float(pf.get(m, 0.0)) > delta:
                    head = v["cand"][b["ckey"]]
                    new = ([head] + [s for s in v["final"] if key(s) != b["ckey"]])[:25]
                    n_sw["win" if b["ckey"] == t else ("loss" if v["fkey"] == t else "both_wrong")] += 1
            rr["arb"].append(rr_of(new))
        out[name] = ({k: np.asarray(x) for k, x in rr.items()}, n_sw)
    return out


def main():
    assert AS.BASE_VARIANT == "c027r", "run with ARB_BASE_VARIANT=c027r (expA99 lineage)"
    orig = AS.run_stack     # own cache-file prefix (arbiter_study --tag genD may run at the same time)
    AS.run_stack = lambda data, fp, tag, mode: orig(data, fp, "noc_" + tag, mode)
    frames, lists, key = [], {}, None
    for name, panel, c3 in AS.PANELS:
        if not (S.VAL / panel / "npx" / "stage_cache" / "base.json").exists():
            raise SystemExit(f"missing panel {name} {panel}")
        df, L, key = AS.panel_rows(name, panel, c3)
        frames.append(df); lists[name] = L
    df = pd.concat(frames, ignore_index=True)
    df["prob"] = AS.oof_probs(df)
    per = {}
    for name, (v, n_sw) in policy_rr_noc(df, lists, key, DELTA).items():
        d, lo, hi = PR.H.bootstrap_delta(v["arb"], v["base"])
        per[name] = dict(delta=d, ci=[lo, hi], wins=int((v["arb"] > v["base"]).sum()),
                         losses=int((v["arb"] < v["base"]).sum()), mrr_base=float(v["base"].mean()),
                         mrr_arb=float(v["arb"].mean()), switches=n_sw)
    ok = bool(per["npx-lib"]["delta"] >= -0.003 and per["nospece2"]["delta"] >= -0.003
              and per["npx-dbdrop"]["delta"] >= -0.003 and per["npx-class3"]["ci"][0] > 0)
    res = dict(rule="expA105 pre-registered 17 Oct 2026 ~10:40 UTC (docstring)", delta=DELTA, pc_max_rank=PC_MAX_RANK,
               rows=int(len(df)), per_panel=per, candidate=ok)
    dest = Path(os.environ.get("OUT", S.VAL / "arbiter_noc_study_c027r.json"))
    dest.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(dict(candidate=ok, **{n: dict(delta=round(p["delta"], 4), ci=[round(x, 4) for x in p["ci"]],
                                                  sw=p["switches"]) for n, p in per.items()}), indent=1))


if __name__ == "__main__":
    main()
