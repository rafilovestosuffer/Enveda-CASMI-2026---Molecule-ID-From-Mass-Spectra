"""expA112: "same formula first below rank 1" reorder of the final list. CPU replay, aggregates only.

    .venv/Scripts/python.exe EXP/EXP002/harness/formula_first_study.py

PRE-REGISTERED 17 Oct 2026 ~17:50 UTC, before any number of this reorder.
Why: in the class-3 simulation our final top-1 carries the truth's molecular formula for 96-97% of molecules (98% within
the top 3; measured 17 Oct for the FRIGID formula question), yet ranks 2-25 interleave candidates of other formulas.
Formula assignment rests on the precursor mass and fragment evidence, not on popularity, so the reorder is
fame-independent in mechanism.
Reorder (deterministic, no tuning): keep rank 1; among ranks 2-25, candidates whose RDKit molecular formula equals the
rank-1 candidate's formula move ahead of the others; relative order inside each group is unchanged. Unparseable SMILES
count as "other formula".
Stacks: c027r (the child-027 replay) -- decides; the child-040 composition (expA107: noc arbiter + genr2 with OOF
probabilities, harness/arbiter_noc_genr2_study.py logic) -- reported as "on top of child-040".
Panels: npx-lib, nospece2, npx-dbdrop, npx-class3 (A dumps).
RULE: candidate iff vs c027r NPX lib and nospece2 deltas >= -0.003, NPX dbdrop delta >= 0 and class-3 sim CI low > 0.
Output: reports/val/formula_first_study.json
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gen_study as GS  # noqa: E402
import loss_anatomy as LA  # noqa: E402
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402

PANELS = [("npx-lib", "enveda-exp002-npx-lib-full", False), ("nospece2", "enveda-exp002-npx-nospece2-ccby", False),
          ("npx-dbdrop", "enveda-exp002-npx-dbdrop-full", False), ("npx-class3", "enveda-exp002-npx-dbdrop-full", True)]


def formula_first(lst, form):
    if len(lst) < 3:
        return list(lst)
    f0 = form(lst[0])
    same = [s for s in lst[1:] if f0 is not None and form(s) == f0]
    other = [s for s in lst[1:] if not (f0 is not None and form(s) == f0)]
    return [lst[0]] + same + other


def main():
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog("rdApp.*")
    cache = {}

    def form(s):
        if s not in cache:
            m = Chem.MolFromSmiles(s)
            cache[s] = CalcMolFormula(m) if m is not None else None
        return cache[s]
    res = {}
    for name, panel, c3 in PANELS:
        data, fp = GS.load(panel, c3)
        key = data["key"]
        final, _ = LA.run_stack(data, fp, f"ff_{name}", None, "c027r")
        truth = {str(m): key(s) for m, s in data["lab"]["smiles"].items()}
        a, x, moved = [], [], 0
        for m, t in truth.items():
            L = final.get(m) or []
            N = formula_first(L[:25], form)
            moved += int(N != L[:25])
            rr = lambda lst: next((1.0 / i for i, s in enumerate(lst[:25], 1) if key(s) == t), 0.0)
            a.append(rr(L)); x.append(rr(N))
        a, x = np.asarray(a), np.asarray(x)
        d, lo, hi = PR.H.bootstrap_delta(x, a)
        res[name] = dict(mrr_c027r=float(a.mean()), mrr_ff=float(x.mean()), delta=d, ci=[lo, hi], wins=int((x > a).sum()),
                         losses=int((x < a).sum()), lists_changed=moved)
    ok = bool(res["npx-lib"]["delta"] >= -0.003 and res["nospece2"]["delta"] >= -0.003 and res["npx-dbdrop"]["delta"] >= 0
              and res["npx-class3"]["ci"][0] > 0)
    out = dict(rule="expA112 pre-registered 17 Oct 2026 ~17:50 UTC (docstring)", panels=res, candidate=ok,
               note="decides on the c027r stack; the child-040 composition is a follow-up only if this passes")
    dest = Path(os.environ.get("OUT", S.VAL / "formula_first_study.json"))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(dict(candidate=ok, **{n: (round(v["delta"], 4), v["wins"], v["losses"], v["lists_changed"])
                                         for n, v in res.items()}), indent=1))


if __name__ == "__main__":
    main()
