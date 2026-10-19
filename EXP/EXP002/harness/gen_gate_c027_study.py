"""expA106: library-gated generator config X on the deployed child-027 base. CPU replay, aggregates only.

    .venv/Scripts/python.exe EXP/EXP002/harness/gen_gate_c027_study.py [TAG]        # TAG = genD (default)

PRE-REGISTERED 17 Oct 2026 ~11:20 UTC, before any number of this variant and before the expA102 result (c027r + D,
ungated) was read. Disclosed: the expA90 result (child-028 lineage) had been read: config D gives class-3 sim +0.086
but NPX lib -0.0055 (0W/6L) and nospece2 -0.004, i.e. it fails the do-no-harm clauses there.
Gate: per molecule, use config X's engine-1 output only if lib_max < T, else config A's. lib_max (engine 1's best
library-spectrum score over the pool candidates) is identical in the A and X dumps for all 750 panel molecules (checked:
generated structures carry no library spectra), so the gate is computable before generation in a kernel (a pool-only
library pre-pass). T = 0.80 was fixed WITHOUT looking at any X outcome: it maximises Youden's J between the lib_max
distributions of the NPX lib panel (class 1) and the NPX dbdrop panel (no own library spectra): 77.6% of lib molecules
>= 0.80, 16.8% of dbdrop / nospece2 molecules.
Simulation: per molecule, every stage entry (base, pc, eng, ice, gl, e1, dreams, fragment scores) comes from the X dump
if lib_max < T, else from the A dump; then the c027r stack replays on the mixed data. Approximation (reported, not
corrected): in a kernel the ICE time budget is shared across molecules, so coverage could differ slightly from either dump.
Panels and clauses as expA102: npx-dbdrop, npx-class3 (purge_pc), npx-lib, nospece2 EXACT.
RULE: child-036g = child-027 + gated X is a candidate iff for the c027r stack (i) npx-class3 delta CI low > 0,
(ii) npx-dbdrop delta >= 0, (iii) npx-lib delta >= -0.003, (iv) nospece2 exact delta >= -0.003.
Output: reports/val/gen_gate_c027_study_<TAG>.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_cfg_study as GC  # noqa: E402
import gen_study as GS  # noqa: E402
import c027_stack_study as S  # noqa: E402

T = 0.80
STACKS = (("c027r", "c027r", None),)
PER_MOL = ("base", "pc", "eng", "ice", "gl", "e1", "dreams")


def mix(a, fa, x, fx, tag, name):
    """Copy of a where molecules with lib_max < T take every per-molecule stage entry (and fragment scores) from x."""
    m = dict(a)
    low = {k for k, v in a["base"].items() if float(v[2]) < T}
    assert all(abs(float(a["base"][k][2]) - float(x["base"][k][2])) < 1e-9 for k in a["base"]), "lib_max differs A vs X"
    for f in PER_MOL:
        da, dx = a.get(f), x.get(f)
        if not isinstance(da, dict) or not isinstance(dx, dict):
            continue
        out = dict(da)
        for k in low:
            for kk in (k, int(k) if str(k).isdigit() else k):
                if kk in dx:
                    out[kk] = dx[kk]
                elif kk in out and kk in da and f != "base":
                    out.pop(kk, None)       # X has no entry for this molecule: none in the mixed data either
        m[f] = out
    smap_a, smap_x = a["score_key"], x["score_key"]
    m["score_key"] = lambda s, _a=smap_a, _x=smap_x: (_x(s) if _safe(_x, s) else _a(s))
    ka, kx = a["key"], x["key"]
    m["key"] = ka
    frag_a = json.loads(Path(fa).read_text(encoding="utf-8"))
    frag_x = json.loads(Path(fx).read_text(encoding="utf-8"))
    frag = {k: v for k, v in frag_a.items() if k not in low}
    for k in low:
        if k in frag_x:
            frag[k] = frag_x[k]
    fm = S.CACHE / f"frag_all_gate_{tag}_{name}.json"
    fm.write_text(json.dumps(frag))
    return m, fm, len(low)


def _safe(f, s):
    try:
        f(s)
        return True
    except KeyError:
        return False


def main():
    tag = (sys.argv[1:] or ["genD"])[0]
    GC.STACKS = STACKS
    res, n_low = {}, {}
    for name, panel_x, panel_a, class3 in (("npx-dbdrop", f"enveda-exp002-npx-dbdrop-{tag}", "enveda-exp002-npx-dbdrop-full", False),
                                           ("npx-class3", f"enveda-exp002-npx-dbdrop-{tag}", "enveda-exp002-npx-dbdrop-full", True),
                                           ("npx-lib", f"enveda-exp002-npx-lib-{tag}", "enveda-exp002-npx-lib-full", False),
                                           ("nospece2_exact", f"enveda-exp002-npx-nospece2-ccby-{tag}", "enveda-exp002-npx-nospece2-ccby", False)):
        a, fa = GS.load(panel_a, class3)
        x, fx = GS.load(panel_x, class3)
        assert list(a["lab"].index) == list(x["lab"].index), f"{name}: panel molecules differ between the two dumps"
        g, fg, n_low[name] = mix(a, fa, x, fx, tag, name)
        res[name] = GC.compare(f"gate_{name}", a, fa, g, fg, tag)
    d = {k: v["c027r"] for k, v in res.items()}
    ok = (d["npx-class3"]["ci"][0] > 0 and d["npx-dbdrop"]["delta"] >= 0 and d["npx-lib"]["delta"] >= -0.003
          and d["nospece2_exact"]["delta"] >= -0.003)
    out = dict(rule="expA106 pre-registered 17 Oct 2026 ~11:20 UTC (docstring)", tag=tag, threshold=T, gated_molecules=n_low,
               panels=res, verdict=dict(candidate=bool(ok), **{k: round(v["delta"], 4) for k, v in d.items()}))
    dest = Path(os.environ.get("OUT", S.VAL / f"gen_gate_c027_study_{tag}.json"))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out["verdict"], indent=1), "gated (lib_max < T) molecules:", n_low)


if __name__ == "__main__":
    main()
