"""expA96 extension (reporting only; the pre-registered rule vs child-029 already decided): the out-of-fold arbiter
(primary DELTA 0.10, same folds and features as arbiter_study.py) against the stacks WITHOUT E1 in the final list:
c027r (child-027 replay, the best stack that passes the child-028 reference) and c026r (child-026, scored 0.450).

    .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_vs_base.py

Needed because child-028 failed its nospece2 gate (D-2026-10-17-03) and child-032 sits on the child-028 lineage.
Per panel: MRR of c026r / c027r / c028 / arbiter and paired bootstrap deltas arbiter - c027r, arbiter - c026r.
Molecule order: the panel's label order (the same order arbiter_study uses). Aggregates only.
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
import gen_study as GS  # noqa: E402
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402
import npx_validation as NV  # noqa: E402


def base_rr(data, fp, name, variant):
    cells = S.cells_for(S.VARIANTS[variant])
    cov, tags = S.CACHE / f"cov_avb_{name}_{variant}.json", S.CACHE / f"e2r2_avb_{name}_{variant}.json"
    cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{fp}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                        f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
    sub, _, _ = PR.replay(data, "c009", cells)
    lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
    truth = {str(m): data["key"](s) for m, s in data["lab"]["smiles"].items()}
    _, rr = NV.score_lists(lists, truth, data["key"])
    return rr


def main():
    frames, lists, key, extra = [], {}, None, {}
    for name, panel, c3 in A.PANELS:
        df, L, key = A.panel_rows(name, panel, c3)
        frames.append(df); lists[name] = L
        data, fp = GS.load(panel, c3)
        extra[name] = {v: base_rr(data, fp, name, v) for v in ("c026r", "c027r")}
    df = pd.concat(frames, ignore_index=True)
    df["prob"] = A.oof_probs(df)
    rr = A.policy_rr(df, lists, key, 0.10)
    out = {}
    for name, v in rr.items():
        r = dict(mrr={k: float(x.mean()) for k, x in v.items()},
                 mrr_c026r=float(extra[name]["c026r"].mean()), mrr_c027r=float(extra[name]["c027r"].mean()))
        for ref in ("c026r", "c027r"):
            d, lo, hi = PR.H.bootstrap_delta(v["arb"], extra[name][ref])
            r[f"arb_vs_{ref}"] = dict(delta=d, ci=[lo, hi], wins=int((v["arb"] > extra[name][ref]).sum()),
                                      losses=int((v["arb"] < extra[name][ref]).sum()))
        out[name] = r
    res = dict(rule="expA96 extension, reporting only (docstring)", panels=out)
    (S.VAL / "arbiter_vs_base.json").write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({n: {k: (round(v["delta"], 4), [round(c, 4) for c in v["ci"]]) for k, v in r.items() if k.startswith("arb_vs")}
                      for n, r in out.items()}, indent=1))


if __name__ == "__main__":
    main()
