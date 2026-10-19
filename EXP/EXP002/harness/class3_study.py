"""expA75: class-3 simulation (hidden-test 'novel structure: not in PubChem') on the NPX dbdrop dump. CPU, aggregates only.

The organizer Data page defines three hidden-test classes: (1) public library spectra, (2) known structure (PubChem or
COCONUT) without public spectra, (3) not in PubChem at all, "must be predicted de novo". NPX dbdrop already purges the
truth from train spectra, the engine-1 pool, engine 2 and the DreaMS tail; the PubChem tier still holds it (242/250).
This replay additionally removes every metric-equivalent of the truth from the cached PubChem lists, so the only route
left is engine 1's generated derivatives (engine.generate: <=2-step derivatives of the 6 strongest spectral analogs).

Approximation (diagnostic only): when the removed truth was the PubChem top-1, the promotion inputs are re-derived from
the new top where the dump allows it (fz_top = new pc_fz[0]); S and top_pop of the new top are not in the dump, so the
S-based promotion clause is disabled for those molecules (S = None). ICE/GL/E1/FRAG scores are unchanged.

Reported per variant (c027r = the submitted c027 stack replay, e1all_lock = child-028): MRR, top-1, hit@25 over all 250;
how many truths are still present (generated) in the pre-fusion base list, their best base rank, and their final rank.
No rule, no child: this sizes the class-3 route and shows where fusion loses generated truths.
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import npx_validation as NV  # noqa: E402
import c027_stack_study as S  # noqa: E402

PANEL = "enveda-exp002-npx-dbdrop-full"


def purge_pc(data):
    """Remove truth-equivalent entries from every PubChem list (by the official metric key)."""
    key = data["key"]
    truth = {m: key(s) for m, s in data["lab"]["smiles"].items()}
    pc = copy.deepcopy(data["pc"])
    st = dict(lists=0, removed=0, top1_removed=0)
    for m, p in pc.items():
        t = truth.get(str(m))
        lst = list(p.get("pc") or [])
        if not lst or t is None:
            continue
        keep = [i for i, s in enumerate(lst) if key(s) != t]
        if len(keep) == len(lst):
            continue
        st["lists"] += 1
        st["removed"] += len(lst) - len(keep)
        if 0 not in keep:
            st["top1_removed"] += 1
        for k in ("pc", "pc_fz", "pc_keys", "pc_form"):
            if isinstance(p.get(k), list) and len(p[k]) == len(lst):
                p[k] = [p[k][i] for i in keep]
        if 0 not in keep:
            p["fz_top"] = p["pc_fz"][0] if p.get("pc_fz") else None
            p["S"] = None
    d2 = dict(data)
    d2["pc"] = pc
    return d2, st, truth


def base_presence(data, truth):
    key = data["key"]
    out = {}
    for m, v in data["base"].items():
        t = truth.get(str(m))
        r = next((i + 1 for i, s in enumerate(v[0]) if key(s) == t), None)
        out[str(m)] = (r, bool(r) and str(v[4][r - 1]).endswith("|gen"))
    return out


def run():
    d = PR.load_npx_stage(S.VAL / PANEL / "npx" / "stage_cache")
    frag_path = S.CACHE / f"frag_all_{PANEL}.json"
    if not frag_path.exists():
        frag, _ = S.frag_module()
        S.load(PANEL, frag)
    data, pst, truth = purge_pc(d)
    pres = base_presence(data, truth)
    out = dict(panel=PANEL, molecules=len(truth), pc_purge=pst,
               truth_in_base=sum(1 for r, g in pres.values() if r), truth_in_base_generated=sum(1 for r, g in pres.values() if g),
               base_rank_hist={str(k): int(v) for k, v in zip(*np.unique([min(r, 26) for r, g in pres.values() if r],
                                                                          return_counts=True))} if any(r for r, _ in pres.values()) else {})
    for name in ("c027r", "e1all_lock"):
        cells = S.cells_for(S.VARIANTS[name])
        cov, tags = S.CACHE / f"cov_class3_{name}.json", S.CACHE / f"e2r2_class3_{name}.json"
        cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                            f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
        sub, _, _ = PR.replay(data, "c009", cells)
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        sc, rr = NV.score_lists(lists, truth, data["key"])
        fin = {m: next((i + 1 for i, s in enumerate(lists.get(m, [])[:25]) if data["key"](s) == truth[m]), None)
               for m in truth}
        gen_m = [m for m, (r, g) in pres.items() if g]
        out[name] = dict(sc, generated_truths=len(gen_m),
                         generated_final_top1=sum(1 for m in gen_m if fin[m] == 1),
                         generated_final_top25=sum(1 for m in gen_m if fin[m]),
                         generated_base_top1=sum(1 for m in gen_m if pres[m][0] == 1),
                         generated_lost_after_base_top3=sum(1 for m in gen_m if pres[m][0] <= 3 and (fin[m] or 99) > 3))
    return out


if __name__ == "__main__":
    res = run()
    dest = Path(os.environ.get("OUT", S.VAL / "class3_study.json"))
    dest.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, indent=1, default=float))
