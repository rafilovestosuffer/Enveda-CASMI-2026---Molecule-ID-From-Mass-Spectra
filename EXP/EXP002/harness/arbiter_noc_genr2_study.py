"""expA107: child-038's no-PubChem-switch arbiter followed by the genr2 rule (engine 1's generated top-1 at rank 2),
child-027 base. CPU replay, aggregates only.

    ARB_BASE_VARIANT=c027r .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_noc_genr2_study.py

PRE-REGISTERED 17 Oct 2026 ~11:25 UTC, before any number of this composition. Both parts were chosen earlier by their own
pre-registered rules (expA105 PASS; expA76 genr2 PASS on the c027 base) and both are queued for 18 Oct as separate
children; the 17 Oct genlock probe (+0.008) supports the generated head. This study only checks that composing them does
no harm, so a combined child can follow one day earlier if both score well publicly.
Composition (the order the kernel would run: ARB cell, then GEN cell): new = noc_arbiter(c027r final list); then if
engine 1's generated base top-1 G exists, the pre-fusion top-1 is G (string equality, as the kernel cell) and new[0] is
not G (metric identity), G moves to rank 2 (its other occurrence removed, cut to 25) -- harness/gen_study.py GEN_BLOCK.
Same rows / model / folds / DELTA 0.10 / switch filter (rk_pc > 25) as expA105.
RULE: candidate iff vs c027r NPX lib >= -0.003, nospece2 >= -0.003, NPX dbdrop >= -0.003 and class-3 sim CI low > 0.
Also reported: the composition vs the noc arbiter alone (the genr2 increment).
Output: reports/val/arbiter_noc_genr2_study_c027r.json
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
import arbiter_noc_study as NOC  # noqa: E402
import gen_study as GS  # noqa: E402
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402

DELTA = NOC.DELTA
CAP = {}


def main():
    assert AS.BASE_VARIANT == "c027r", "run with ARB_BASE_VARIANT=c027r (expA99 lineage)"
    orig_stack = AS.run_stack
    AS.run_stack = lambda data, fp, tag, mode: orig_stack(data, fp, "cmp_" + tag, mode)
    orig28 = AS.run_c028

    def cap28(data, fp, name):
        final, pre = orig28(data, fp, name)
        CAP[name] = (pre, GS.gen_top(data))
        return final, pre
    AS.run_c028 = cap28
    frames, lists, key = [], {}, None
    for name, panel, c3 in AS.PANELS:
        if not (S.VAL / panel / "npx" / "stage_cache" / "base.json").exists():
            raise SystemExit(f"missing panel {name} {panel}")
        df, L, key = AS.panel_rows(name, panel, c3)
        frames.append(df); lists[name] = L
    df = pd.concat(frames, ignore_index=True)
    df["prob"] = AS.oof_probs(df)
    per = {}
    for name, sub in df.groupby("panel", sort=False):
        L = lists[name]
        pre, gen = CAP[name]
        elig = sub[(sub.rk_pc > NOC.PC_MAX_RANK) | (sub.is_F == 1)]
        best = elig[elig.is_F == 0].sort_values("prob", ascending=False).groupby("mid").head(1).set_index("mid")
        pf = sub[sub.is_F == 1].set_index("mid")["prob"]
        rr = {"base": [], "noc": [], "noc_genr2": []}
        n_g = 0
        for m, v in L.items():
            t = v["truth"]

            def rr_of(lst):
                return next((1.0 / i for i, s in enumerate(lst[:25], 1) if key(s) == t), 0.0)
            new = v["final"]
            if m in best.index and v["fkey"] is not None:
                b = best.loc[m]
                if b["ckey"] != v["fkey"] and b["prob"] - float(pf.get(m, 0.0)) > DELTA:
                    new = ([v["cand"][b["ckey"]]] + [s for s in v["final"] if key(s) != b["ckey"]])[:25]
            comp = list(new)
            g = gen.get(str(m))
            if g and (pre.get(str(m)) or [None])[0] == g:
                gk = key(g)
                rest = [s for s in comp if key(s) != gk]
                if comp and key(comp[0]) != gk:
                    comp = (rest[:1] + [g] + rest[1:])[:25]
                    n_g += 1
            rr["base"].append(rr_of(v["final"])); rr["noc"].append(rr_of(new)); rr["noc_genr2"].append(rr_of(comp))
        v = {k: np.asarray(x) for k, x in rr.items()}
        d, lo, hi = PR.H.bootstrap_delta(v["noc_genr2"], v["base"])
        d2, lo2, hi2 = PR.H.bootstrap_delta(v["noc_genr2"], v["noc"])
        per[name] = dict(delta=d, ci=[lo, hi], wins=int((v["noc_genr2"] > v["base"]).sum()),
                         losses=int((v["noc_genr2"] < v["base"]).sum()), vs_noc=dict(delta=d2, ci=[lo2, hi2]),
                         genr2_applied=n_g, mrr={k: float(x.mean()) for k, x in v.items()})
    ok = bool(per["npx-lib"]["delta"] >= -0.003 and per["nospece2"]["delta"] >= -0.003
              and per["npx-dbdrop"]["delta"] >= -0.003 and per["npx-class3"]["ci"][0] > 0)
    res = dict(rule="expA107 pre-registered 17 Oct 2026 ~11:25 UTC (docstring)", delta=DELTA, per_panel=per, candidate=ok)
    dest = Path(os.environ.get("OUT", S.VAL / "arbiter_noc_genr2_study_c027r.json"))
    dest.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(dict(candidate=ok, **{n: dict(delta=round(p["delta"], 4), vs_noc=round(p["vs_noc"]["delta"], 4),
                                                  applied=p["genr2_applied"]) for n, p in per.items()}), indent=1))


if __name__ == "__main__":
    main()
