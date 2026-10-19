"""expA117: a rank-2 / rank-3 hedge for engine 1's first GENERATED candidate when the final top-1 is not generated, on the
child-042 composition (config D dumps). CPU replay, aggregates only.

    ARB_BASE_VARIANT=c027r .venv/Scripts/python.exe EXP/EXP002/harness/gen_hedge_study.py

PRE-REGISTERED 17 Oct 2026 ~22:00 UTC, before any number of these hedges. Disclosed beforehand (scratch diagnostic
expA116 / gen_rank_fwd): on the class-3 sim under D, 48 generated truths sit at engine-1 base rank >= 2, the base top-1
is then a same-formula pool structure (47/48), E1 prefers the truth over that top-1 in 28/47, GLACIER 23/36, ICEBERG
22/38; the child-042 final ranks of these truths are mostly 3-25. genr2 never fires there (it needs a generated base top-1).
Variants (fixed now): g* = the first '|gen' candidate in engine 1's base list (base order). Fire only when the final
top-1 is not a generated structure (metric key not among the base list's '|gen' keys).
  H2  : insert g* at final rank 2 unless it is already at rank <= 2.
  H2E : H2, only when E1(g*) > E1(final top-1), both scored (E1 scores looked up by metric key in the dump's e1 table).
  H3  : insert g* at final rank 3 unless it is already at rank <= 3.
Primary stack: the child-042 composition on the genD dumps (arbiter_study.PANELS_TAGGED['genD']), computed exactly as
harness/c040_genD_study.py (OOF arbiter probabilities, switch only to rk_pc > 25, then genr2). Secondary (reported only):
the child-040 composition on the A dumps.
RULE per variant on the primary stack, vs the same composition without the hedge: candidate iff class-3 sim CI low > 0,
NPX dbdrop delta >= 0, NPX lib delta >= -0.003 and nospece2 delta >= -0.003. Several pass -> the largest class-3 delta;
ties -> H2E. The class-3 sim's pool top-1 is wrong by construction, so the three do-no-harm clauses carry the decision.
Output: reports/val/gen_hedge_study.json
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
import c027_stack_study as S  # noqa: E402
import gen_study as GS  # noqa: E402
import production_replay as PR  # noqa: E402

DELTA = NOC.DELTA
VARIANTS = ("H2", "H2E", "H3")


def compositions(panels, prefix):
    """Per panel {molecule: (truth key, child-040-style composed list, gen keys, first gen smiles, e1 by key)}."""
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
    for (name, panel, c3), (pname, sub) in zip(panels, df.groupby("panel", sort=False)):
        assert name == pname, (name, pname)
        data, _ = GS.load(panel, c3)
        L = lists[name]
        pre, gen = cap[name]
        elig = sub[(sub.rk_pc > NOC.PC_MAX_RANK) | (sub.is_F == 1)]
        best = elig[elig.is_F == 0].sort_values("prob", ascending=False).groupby("mid").head(1).set_index("mid")
        pf = sub[sub.is_F == 1].set_index("mid")["prob"]
        res = {}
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
            bl = data["base"].get(str(m)) or [[], [], 0.0, [], []]
            gens = [s for s, tag in zip(bl[0], bl[4]) if str(tag).endswith("|gen")]
            e1 = {}
            for s, sc in ((data["e1"].get(str(m)) or {}).items()):
                if sc is not None:
                    e1.setdefault(key(s), float(sc))
            res[str(m)] = (t, comp, {key(s) for s in gens}, (gens[0] if gens else None), e1)
        out[name] = res
    return out, key


def hedge(variant, comp, gkeys, g, e1, key):
    if not comp or g is None or key(comp[0]) in gkeys:
        return comp
    pos = 2 if variant in ("H2", "H2E") else 3
    kg = key(g)
    cur = next((i for i, s in enumerate(comp[:25], 1) if key(s) == kg), None)
    if cur is not None and cur <= pos:
        return comp
    if variant == "H2E":
        a, b = e1.get(kg), e1.get(key(comp[0]))
        if a is None or b is None or not a > b:
            return comp
    rest = [s for s in comp if key(s) != kg]
    return (rest[:pos - 1] + [g] + rest[pos - 1:])[:25]


def evaluate(comps, key):
    per = {}
    for name, rows in comps.items():
        ms = sorted(rows)
        rr = lambda lst, t: next((1.0 / i for i, s in enumerate(lst[:25], 1) if key(s) == t), 0.0)
        base = np.asarray([rr(rows[m][1], rows[m][0]) for m in ms])
        per[name] = {}
        for vname in VARIANTS:
            lists = [hedge(vname, rows[m][1], rows[m][2], rows[m][3], rows[m][4], key) for m in ms]
            x = np.asarray([rr(l, rows[m][0]) for l, m in zip(lists, ms)])
            d, lo, hi = PR.H.bootstrap_delta(x, base)
            per[name][vname] = dict(mrr_base=float(base.mean()), mrr=float(x.mean()), delta=d, ci=[lo, hi],
                                    wins=int((x > base).sum()), losses=int((x < base).sum()),
                                    fired=int(sum(1 for l, m in zip(lists, ms) if l != rows[m][1])))
    return per


def passes(per, v):
    return bool(per["npx-class3"][v]["ci"][0] > 0 and per["npx-dbdrop"][v]["delta"] >= 0
                and per["npx-lib"][v]["delta"] >= -0.003 and per["nospece2"][v]["delta"] >= -0.003)


def main():
    assert AS.BASE_VARIANT == "c027r", "run with ARB_BASE_VARIANT=c027r"
    d_comps, key = compositions(AS.PANELS_TAGGED["genD"], "ghD_")
    primary = evaluate(d_comps, key)
    a_comps, _ = compositions(AS.PANELS, "ghA_")
    secondary = evaluate(a_comps, key)
    ok = {v: passes(primary, v) for v in VARIANTS}
    good = [v for v in VARIANTS if ok[v]]
    choice = (max(good, key=lambda v: (primary["npx-class3"][v]["delta"], v == "H2E")) if good else None)
    res = dict(rule="expA117 pre-registered 17 Oct 2026 ~22:00 UTC (docstring)", primary_child042_genD=primary,
               secondary_child040_A=secondary, candidate=ok, choice=choice)
    dest = Path(os.environ.get("OUT", S.VAL / "gen_hedge_study.json"))
    dest.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(dict(choice=choice, candidate=ok, **{f"{n}:{v}": (round(primary[n][v]["delta"], 4), primary[n][v]["wins"],
                                                                     primary[n][v]["losses"], primary[n][v]["fired"])
                                                          for n in primary for v in VARIANTS}), indent=1))


if __name__ == "__main__":
    main()
