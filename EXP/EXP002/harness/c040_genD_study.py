"""expA109: the child-040 stack (c027 + expA105 no-PubChem-switch arbiter + genr2) on generator config D vs config A.
CPU replay, aggregates only.

    ARB_BASE_VARIANT=c027r .venv/Scripts/python.exe EXP/EXP002/harness/c040_genD_study.py

PRE-REGISTERED 17 Oct 2026 ~11:55 UTC, before any number of this comparison. Disclosed: expA102 (D on plain c027) and
expA106 (lib-gated D) were read; both fail only their nospece2 clause (-0.0036 / -0.0052) with large class-3 gains.
Hypothesis: child-040's arbiter can revert rank 1 to the pre-fusion pool head, which is exactly where D's in-pool cost sits.
Design (the expA90 / expA102 design, paired per molecule on the same 250 NPX molecules): the full child-040 composition
(harness/arbiter_noc_genr2_study.py logic: rows / features / LogisticRegression / 5-fold GroupKFold OOF / DELTA 0.10 /
switch only to rk_pc > 25 / then genr2) computed separately on (a) the A dumps (arbiter_study.PANELS) and (b) the D
dumps (arbiter_study.PANELS_TAGGED['genD']); each side's OOF model is fit on its own rows (a D child would refit on D
panels). Delta = (b) - (a) per molecule, paired bootstrap.
RULE: child-040 + D is a candidate iff (i) npx-class3 CI low > 0, (ii) npx-dbdrop delta >= 0, (iii) npx-lib delta >=
-0.003, (iv) nospece2 delta >= -0.003 (nospece2 = the exact nospece2-genD dump vs nospece2 A).
Output: reports/val/c040_genD_study.json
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


def composition_rr(panels, prefix):
    """Per panel {molecule: reciprocal rank} of the child-040 composition with OOF probabilities on these panels."""
    cap = {}
    orig_stack, orig28 = AS.run_stack, AS.run_c028
    AS.run_stack = lambda data, fp, tag, mode: orig_stack(data, fp, prefix + tag, mode)

    def cap28(data, fp, name):
        final, pre = orig28(data, fp, name)
        cap[name] = (pre, GS.gen_top(data))
        return final, pre
    AS.run_c028 = cap28
    try:
        frames, lists, key = [], {}, None
        for name, panel, c3 in panels:
            if not (S.VAL / panel / "npx" / "stage_cache" / "base.json").exists():
                raise SystemExit(f"missing panel {name} {panel}")
            df, L, key = AS.panel_rows(name, panel, c3)
            frames.append(df); lists[name] = L
    finally:
        AS.run_stack, AS.run_c028 = orig_stack, orig28
    df = pd.concat(frames, ignore_index=True)
    df["prob"] = AS.oof_probs(df)
    out = {}
    for name, sub in df.groupby("panel", sort=False):
        L = lists[name]
        pre, gen = cap[name]
        elig = sub[(sub.rk_pc > NOC.PC_MAX_RANK) | (sub.is_F == 1)]
        best = elig[elig.is_F == 0].sort_values("prob", ascending=False).groupby("mid").head(1).set_index("mid")
        pf = sub[sub.is_F == 1].set_index("mid")["prob"]
        rr = {}
        for m, v in L.items():
            t = v["truth"]
            new = v["final"]
            if m in best.index and v["fkey"] is not None:
                b = best.loc[m]
                if b["ckey"] != v["fkey"] and b["prob"] - float(pf.get(m, 0.0)) > DELTA:
                    new = ([v["cand"][b["ckey"]]] + [s for s in v["final"] if key(s) != b["ckey"]])[:25]
            comp = list(new)
            g = gen.get(str(m))
            if g and (pre.get(str(m)) or [None])[0] == g and comp and key(comp[0]) != key(g):
                rest = [s for s in comp if key(s) != key(g)]
                comp = (rest[:1] + [g] + rest[1:])[:25]
            rr[str(m)] = next((1.0 / i for i, s in enumerate(comp[:25], 1) if key(s) == t), 0.0)
        out[name] = rr
    return out


def main():
    assert AS.BASE_VARIANT == "c027r", "run with ARB_BASE_VARIANT=c027r"
    a = composition_rr(AS.PANELS, "c40A_")
    d = composition_rr(AS.PANELS_TAGGED["genD"], "c40D_")
    per = {}
    for name in a:
        ms = sorted(a[name])
        assert ms == sorted(d[name]), f"{name}: molecules differ between the A and D panels"
        va, vd = np.asarray([a[name][m] for m in ms]), np.asarray([d[name][m] for m in ms])
        dl, lo, hi = PR.H.bootstrap_delta(vd, va)
        per[name] = dict(mrr_A=float(va.mean()), mrr_D=float(vd.mean()), delta=dl, ci=[lo, hi],
                         wins=int((vd > va).sum()), losses=int((vd < va).sum()))
    ok = bool(per["npx-class3"]["ci"][0] > 0 and per["npx-dbdrop"]["delta"] >= 0 and per["npx-lib"]["delta"] >= -0.003
              and per["nospece2"]["delta"] >= -0.003)
    res = dict(rule="expA109 pre-registered 17 Oct 2026 ~11:55 UTC (docstring)", per_panel=per, candidate=ok)
    dest = Path(os.environ.get("OUT", S.VAL / "c040_genD_study.json"))
    dest.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(dict(candidate=ok, **{n: (round(p["delta"], 4), p["wins"], p["losses"]) for n, p in per.items()}), indent=1))


if __name__ == "__main__":
    main()
