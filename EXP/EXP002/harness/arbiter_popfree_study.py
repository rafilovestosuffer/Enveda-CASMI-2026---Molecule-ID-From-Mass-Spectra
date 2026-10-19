"""expA104: pop-free class-aware arbiter + switch decomposition, child-027 base. CPU replay, aggregates only.

    ARB_BASE_VARIANT=c027r .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_popfree_study.py

PRE-REGISTERED 17 Oct 2026 ~10:55 UTC, before any number of this variant existed.
Why (expA103): the four NPX panels share 250 famous truths (popularity alone ranks ~67% of them #1), so the expA99
arbiter can learn "trust a popular PubChem top-1", which fails on obscure molecules (c003 -0.034, c016 -0.024 public).
Variant: the SAME rows, model, folds and policy as expA99 (harness/arbiter_study.py with ARB_BASE_VARIANT=c027r), with
the two popularity-driven molecule features removed: `pop` (log1p of the PubChem top-1 popularity) and `promoted`
(the promotion rule, which reads popularity >= 5). Kept: S and rel (fingerprint fit), lib_max, ranks, forward-model z.
The C head itself is still the production PubChem order (z(f.z) + 0.25 pop): the variant cannot remove that.
RULE (same clauses as expA99, DELTA 0.10, against c027r): candidate iff NPX lib and nospece2 deltas >= -0.003 and NPX
dbdrop and class-3 sim CI lows > 0. A pass makes it a contingency child (child-037 = child-033 with the pop-free model)
for use only if the public scores of the expA99 arbiter children fall below child-027 (0.450); it is not queued now.
Reported (decides nothing): for the expA99 model and the pop-free model, per panel the number of rank-1 switches, by the
switched-to head (C / G / P / E / F2, multi-flag counted in each) and by PubChem top-1 popularity (top_pop >= 5 vs < 5),
with wins / losses.
Output: reports/val/arbiter_popfree_study_c027r.json
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arbiter_study as AS  # noqa: E402
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402

DROP = ("pop", "promoted")
DELTA = 0.10


def switches(df, lists, key, delta):
    """Per panel: rank-1 switches of the policy, by switched-to head and by C-head popularity, with W/L."""
    out = {}
    for name, sub in df.groupby("panel", sort=False):
        L = lists[name]
        best = sub.sort_values("prob", ascending=False).groupby("mid").head(1).set_index("mid")
        pf = sub[sub.is_F == 1].set_index("mid")["prob"]
        by_head, by_pop = Counter(), Counter()
        n = 0
        for m, v in L.items():
            if m not in best.index or v["fkey"] is None:
                continue
            b = best.loc[m]
            if not (b["ckey"] != v["fkey"] and b["prob"] - float(pf.get(m, 0.0)) > delta):
                continue
            n += 1
            res = "win" if b["ckey"] == v["truth"] else ("loss" if v["fkey"] == v["truth"] else "both_wrong")
            for h in AS.HEADS:
                if b[f"is_{h}"] == 1:
                    by_head[f"{h}:{res}"] += 1
            hi = float(np.expm1(b["pop"])) >= 5.0
            by_pop[f"{'pop_hi' if hi else 'pop_lo'}:{res}"] += 1
        out[name] = dict(switches=n, by_head=dict(sorted(by_head.items())), by_pop=dict(sorted(by_pop.items())))
    return out


def evaluate(df, lists, key):
    rr = AS.policy_rr(df, lists, key, DELTA)
    per = {}
    for name, v in rr.items():
        d, lo, hi = PR.H.bootstrap_delta(v["arb"], v["c028"])
        per[name] = dict(delta=d, ci=[lo, hi], wins=int((v["arb"] > v["c028"]).sum()),
                         losses=int((v["arb"] < v["c028"]).sum()), mrr_base=float(v["c028"].mean()),
                         mrr_arb=float(v["arb"].mean()))
    return per


def main():
    assert AS.BASE_VARIANT == "c027r", "run with ARB_BASE_VARIANT=c027r (expA99 lineage)"
    orig = AS.run_stack     # own cache-file prefix: arbiter_study --tag genD may run at the same time with the same tags
    AS.run_stack = lambda data, fp, tag, mode: orig(data, fp, "pf_" + tag, mode)
    frames, lists, key = [], {}, None
    for name, panel, c3 in AS.PANELS:
        if not (S.VAL / panel / "npx" / "stage_cache" / "base.json").exists():
            raise SystemExit(f"missing panel {name} {panel}")
        df, L, key = AS.panel_rows(name, panel, c3)
        frames.append(df); lists[name] = L
    df = pd.concat(frames, ignore_index=True)
    full = list(AS.FEATS)
    df["prob"] = AS.oof_probs(df)
    res = dict(rule="expA104 pre-registered 17 Oct 2026 ~10:55 UTC (docstring)", rows=int(len(df)), delta=DELTA,
               dropped=list(DROP))
    res["expA99_model"] = dict(per_panel=evaluate(df, lists, key), switches=switches(df, lists, key, DELTA))
    AS.FEATS = [f for f in full if f not in DROP]
    df["prob"] = AS.oof_probs(df)
    AS.FEATS = full
    per = evaluate(df, lists, key)
    res["popfree_model"] = dict(per_panel=per, switches=switches(df, lists, key, DELTA))
    res["popfree_candidate"] = bool(per["npx-lib"]["delta"] >= -0.003 and per["nospece2"]["delta"] >= -0.003
                                    and per["npx-dbdrop"]["ci"][0] > 0 and per["npx-class3"]["ci"][0] > 0)
    dest = Path(os.environ.get("OUT", S.VAL / "arbiter_popfree_study_c027r.json"))
    dest.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(dict(popfree_candidate=res["popfree_candidate"],
                          expA99={n: round(p["delta"], 4) for n, p in res["expA99_model"]["per_panel"].items()},
                          popfree={n: round(p["delta"], 4) for n, p in per.items()}), indent=1))


if __name__ == "__main__":
    main()
