"""expA79: rank-1 arbitration headroom on the child-028 stack (CPU replay, aggregates only).

For every panel molecule, compare three heads: the pre-fusion top-1 (engine 1 base + PubChem merge), engine 2's top-1 and
the final top-1 of the child-028 replay (e1all_lock). Count who is right when they disagree and the MRR an oracle would
reach by moving the right head (if any) to rank 1 (an upper bound, not a deployable gain). Panels: NPX lib, NPX dbdrop,
NPX class-3 simulation (expA75), fold0_np lib / nospec (fold0_np dbdrop excluded: generation-invalid, see expA76).
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import npx_validation as NV  # noqa: E402
import c027_stack_study as S  # noqa: E402
import gen_study as G  # noqa: E402

PANELS = G.PANELS


def run(tag, panel, class3):
    data, frag_path = G.load(panel, class3)
    key = data["key"]
    truth = {m: key(s) for m, s in data["lab"]["smiles"].items()}
    cells = S.cells_for(S.VARIANTS["e1all_lock"])
    cov, tags = S.CACHE / f"cov_arb_{tag}.json", S.CACHE / f"e2r2_arb_{tag}.json"
    cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                        f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
    seen = {}

    def obs(stage, ns):
        if stage == "legacy_fusion":
            seen["pre"] = {k: list(v) for k, v in ns["PREFUSION_LISTS"].items()}
    sub, _, _ = PR.replay(data, "c009", cells, observer=obs)
    final = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
    gen = G.gen_top(data)
    pat, rr_now, rr_oracle = Counter(), [], []
    for m, t in truth.items():
        f = final.get(m, [])
        heads = dict(final=f[0] if f else None, pre=(seen["pre"].get(m) or [None])[0],
                     eng2=((data["eng"].get(m) or {}).get("smiles") or [None])[0])
        ok = {k: (v is not None and key(v) == t) for k, v in heads.items()}
        r = next((1.0 / i for i, s in enumerate(f[:25], 1) if key(s) == t), 0.0)
        rr_now.append(r)
        rr_oracle.append(1.0 if any(ok.values()) else r)
        agree = len({key(v) for v in heads.values() if v is not None}) == 1
        if ok["final"]:
            pat["final right"] += 1
        elif ok["pre"] and ok["eng2"]:
            pat["final wrong, pre+eng2 right"] += 1
        elif ok["pre"]:
            pat["final wrong, only pre right" + (" (generated)" if gen.get(m) == heads["pre"] else "")] += 1
        elif ok["eng2"]:
            pat["final wrong, only eng2 right"] += 1
        else:
            pat["no head right" + (", all agree" if agree else "")] += 1
    return dict(panel=tag, molecules=len(truth), mrr=float(np.mean(rr_now)), oracle_head_mrr=float(np.mean(rr_oracle)),
                headroom=float(np.mean(rr_oracle) - np.mean(rr_now)), patterns=dict(pat))


def main():
    res = [run(*p) for p in PANELS]
    dest = Path(os.environ.get("OUT", S.VAL / "arbiter_headroom.json"))
    dest.write_text(json.dumps(res, indent=1, default=float))
    for r in res:
        print(r["panel"], f"mrr {r['mrr']:.4f} oracle-head {r['oracle_head_mrr']:.4f} headroom {r['headroom']:+.4f}",
              json.dumps(r["patterns"]))


if __name__ == "__main__":
    main()
