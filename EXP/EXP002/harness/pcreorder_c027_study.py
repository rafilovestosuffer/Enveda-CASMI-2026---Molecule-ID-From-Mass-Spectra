"""expA108: child-020's cross-formula PubChem reorder (z(f.z) + z(ICE) + z(GL) + 1.0 z(E1)) on the child-027 base.
Do-no-harm replay on the production-lineage NPX panels. CPU, aggregates only.

    .venv/Scripts/python.exe EXP/EXP002/harness/pcreorder_c027_study.py

PRE-REGISTERED 17 Oct 2026 ~11:45 UTC, before any number of this combination.
Why: the benefit evidence is leak-free and fame-robust already: on obscure HOLD-180 molecules (two independent halves of
1,200, real PubChem candidates) cross-formula ICE+GL beats within-formula by +0.018 and adding E1 by a further +0.030 /
+0.045 (expA55 / expA56). child-027 sits on the c012 / c009 lineage and never got it (c015 / c020 were public-neutral at
0.439). The NPX panels are famous (expA103) and cannot measure that benefit; here they only check that the reorder does no
harm on the other classes.
Replay: production_replay.replay(data, "c020", cells=c027_stack_study.cells_for(VARIANTS["c027r"])) vs the same with
"c009" (= the c027r stack). Panels: npx-lib, nospece2, npx-dbdrop, npx-class3 (dbdrop + purge_pc) on the A dumps.
RULE: candidate iff NPX lib, nospece2 and class-3 sim deltas >= -0.003 and NPX dbdrop delta >= 0.
A pass makes "c027 + E1 inference + c020 reorder" eligible for a child; it changes nothing by itself.
Output: reports/val/pcreorder_c027_study.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import npx_validation as NV  # noqa: E402
import c027_stack_study as S  # noqa: E402
import gen_study as GS  # noqa: E402

PANELS = [("npx-lib", "enveda-exp002-npx-lib-full", False), ("nospece2", "enveda-exp002-npx-nospece2-ccby", False),
          ("npx-dbdrop", "enveda-exp002-npx-dbdrop-full", False), ("npx-class3", "enveda-exp002-npx-dbdrop-full", True)]


def rr_of(data, frag_path, tag, variant):
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    cells = S.cells_for(S.VARIANTS["c027r"])
    cov, tags = (S.CACHE / f"{p}_pcr_{tag}.json" for p in ("cov", "e2r2"))
    cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                        f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
    sub, _, _ = PR.replay(data, variant, cells)
    lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
    _, rr = NV.score_lists(lists, truth, data["key"])
    return rr


def main():
    res = {}
    for name, panel, c3 in PANELS:
        data, fp = GS.load(panel, c3)
        a = rr_of(data, fp, f"{name}_base", "c009")
        x = rr_of(data, fp, f"{name}_c020", "c020")
        d, lo, hi = PR.H.bootstrap_delta(x, a)
        res[name] = dict(mrr_c027r=float(a.mean()), mrr_c027r_c020=float(x.mean()), delta=d, ci=[lo, hi],
                         wins=int((x > a).sum()), losses=int((x < a).sum()))
    ok = bool(res["npx-lib"]["delta"] >= -0.003 and res["nospece2"]["delta"] >= -0.003
              and res["npx-class3"]["delta"] >= -0.003 and res["npx-dbdrop"]["delta"] >= 0)
    out = dict(rule="expA108 pre-registered 17 Oct 2026 ~11:45 UTC (docstring)", panels=res, candidate=ok)
    dest = Path(os.environ.get("OUT", S.VAL / "pcreorder_c027_study.json"))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(dict(candidate=ok, **{n: (round(v["delta"], 4), v["wins"], v["losses"]) for n, v in res.items()}), indent=1))


if __name__ == "__main__":
    main()
