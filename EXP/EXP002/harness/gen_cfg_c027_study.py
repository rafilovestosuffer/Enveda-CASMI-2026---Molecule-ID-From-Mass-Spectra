"""expA102: engine-1 generator config X on the DEPLOYED child-027 base (c027r replay). CPU replay, aggregates only.

    .venv/Scripts/python.exe EXP/EXP002/harness/gen_cfg_c027_study.py [TAG]        # TAG = genD (default)

PRE-REGISTERED 17 Oct 2026 ~10:45 UTC. At writing time the npx-lib-genD dump had been downloaded (10:07 UTC) and the
npx-dbdrop-genD dump earlier (~06:30 UTC), but NO stack replay on any genD dump had been run or read, and the
nospece2-genD dump did not exist locally yet.
Why: expA90 (gen_cfg_study.py) reads config X only on the child-028 / child-029 stacks, and child-028 failed its own
gate (D-2026-10-17-03). The submitted lineage is child-027 (public 0.450). The generator is fame-independent: engine 1's
ranking features hold no popularity term (casmi/engine.py FEATURES), unlike the PubChem channel and the arbiter whose
NPX gains are inflated by famous truths (public notebook "the popularity-prior trap": popularity alone ranks ~67% of
enveda-np-examples truths #1).
Same paired design, panels and dumps as expA90 (the same 250 organizer NPX molecules, config X dump vs config A dump):
  npx-dbdrop (class 2 PubChem-only), npx-class3 (dbdrop dumps + class3_study.purge_pc), npx-lib (class 1),
  nospece2 EXACT (enveda-exp002-npx-nospece2-ccby-<TAG> vs enveda-exp002-npx-nospece2-ccby; the approximate CPU
  substitution is not used here).
Stacks: c027r (child-027 replay: rel150 + FragGap + E2R2, no E1 rerank) -- decides; c027r_r2 (c027r + generated top-1
at rank 2, the child-029 rule on the c027 base) -- reported only.
RULE: child-036 = child-027 + generator X is a candidate iff, for the c027r stack, (i) npx-class3 delta CI low > 0,
(ii) npx-dbdrop delta >= 0, (iii) npx-lib delta >= -0.003, (iv) nospece2 exact delta >= -0.003. If the exact nospece2
dump is missing the verdict is incomplete (no decision). No pooled number decides (the hidden class mix is unknown).
A pass is panel evidence on one famous population; the public score of child-036 is a calibration point, and the
private-first picks still follow D-2026-10-16-05.
Output: reports/val/gen_cfg_c027_study_<TAG>.json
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

STACKS = (("c027r", "c027r", None), ("c027r_r2", "c027r", "r2"))
DECIDES = "c027r"


def main():
    tag = (sys.argv[1:] or ["genD"])[0]
    GC.STACKS = STACKS          # GC.compare iterates GC.STACKS
    res = {}
    for name, panel_x, panel_a, class3 in (("npx-dbdrop", f"enveda-exp002-npx-dbdrop-{tag}", "enveda-exp002-npx-dbdrop-full", False),
                                           ("npx-class3", f"enveda-exp002-npx-dbdrop-{tag}", "enveda-exp002-npx-dbdrop-full", True),
                                           ("npx-lib", f"enveda-exp002-npx-lib-{tag}", "enveda-exp002-npx-lib-full", False),
                                           ("nospece2_exact", f"enveda-exp002-npx-nospece2-ccby-{tag}", "enveda-exp002-npx-nospece2-ccby", False)):
        if not all((S.VAL / p / "npx" / "stage_cache" / "base.json").exists() for p in (panel_x, panel_a)):
            res[name] = dict(missing=[p for p in (panel_x, panel_a)
                                      if not (S.VAL / p / "npx" / "stage_cache" / "base.json").exists()])
            continue
        a, fa = GS.load(panel_a, class3)
        x, fx = GS.load(panel_x, class3)
        assert list(a["lab"].index) == list(x["lab"].index), f"{name}: panel molecules differ between the two dumps"
        res[name] = GC.compare(f"c027_{name}", a, fa, x, fx, tag)
    verdict = {}
    for sname, _, _ in STACKS:
        d = {k: v.get(sname) for k, v in res.items() if isinstance(v, dict) and sname in v}
        need = ("npx-class3", "npx-dbdrop", "npx-lib", "nospece2_exact")
        if any(k not in d for k in need):
            verdict[sname] = dict(complete=False, have=sorted(d))
            continue
        ok = (d["npx-class3"]["ci"][0] > 0 and d["npx-dbdrop"]["delta"] >= 0 and d["npx-lib"]["delta"] >= -0.003
              and d["nospece2_exact"]["delta"] >= -0.003)
        verdict[sname] = dict(complete=True, candidate=bool(ok) if sname == DECIDES else None,
                              reported_only=sname != DECIDES, **{k: round(v["delta"], 4) for k, v in d.items()})
    out = dict(rule="expA102 pre-registered 17 Oct 2026 ~10:45 UTC (docstring)", tag=tag, panels=res, verdict=verdict)
    dest = Path(os.environ.get("OUT", S.VAL / f"gen_cfg_c027_study_{tag}.json"))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    main()
