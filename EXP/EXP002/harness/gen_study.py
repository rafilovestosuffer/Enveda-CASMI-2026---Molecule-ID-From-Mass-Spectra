"""expA76: protect engine 1's generated top-1 (the class-3 route) in the final list. CPU replay, aggregates only.

Why: in the class-3 simulation (expA75: NPX dbdrop with the truth also removed from PubChem) engine 1's generated
derivatives hold the truth for 89/250 molecules and put it at pre-fusion rank 1 for 55; after fusion and the overlays only
16 stay at rank 1. Engine 2 cannot propose generated structures, so its silence is not evidence against them, yet RRF
treats it as such. When the truth is in the pool a generated base top-1 is rare and always wrong (NPX lib 0/250, fold0_np
lib 24/241, nospec 22/244): that is the cost side.

Variants (fixed 16 Oct 2026 before any number was computed), applied after the c027 stack (c027r) or after child-028
(e1all_lock), as the very last step:
  genlock : if the pre-fusion top-1 is engine 1's generated base top-1 (no PubChem promotion displaced it), it becomes
            final rank 1 (its other occurrences removed, the rest keeps order, cut to 25)
  genr2   : the same molecule set, inserted at final rank 2 instead (unchanged if already rank 1)
Panels: NPX lib (class 1), fold0_np lib (class 1), fold0_np nospec (class 2 in pool), NPX dbdrop (class 2 PubChem-only),
NPX dbdrop-class3 (class 3 simulation, expA75). fold0_np dbdrop is excluded: its truth left the pool only in the replay,
after generation had already excluded pool keys, so a generated truth is impossible there by construction.
PRE-REGISTERED READING: a variant is a candidate iff (a) every class-1 panel delta >= -0.003, (b) the class-2 in-pool
panel (fold0_np nospec) delta >= -0.003, (c) the class-3 simulation gains with paired CI low > 0. The hidden class mix is
unknown (organizer Data page), so no pooled number decides it; nospece2 (expA73) joins as a class-2 panel when it exists.
"""
from __future__ import annotations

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
import class3_study as C3  # noqa: E402

PANELS = [("npx-lib", "enveda-exp002-npx-lib-full", False), ("f0-lib", "enveda-exp002-val-fold0np-lib-e1", False),
          ("f0-nospec", "enveda-exp002-val-fold0np-nospec-fs-e1", False),
          ("npx-dbdrop", "enveda-exp002-npx-dbdrop-full", False), ("npx-class3", "enveda-exp002-npx-dbdrop-full", True)]
GEN_BLOCK = """
if GEN_MODE:
    _gs = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _grows = []
    for _gm, _gv in zip(_gs.molecule_id, _gs.smiles):
        _gt = _gv.split(';')
        _g = GEN_TOP.get(_gm)
        if _g and (PREFUSION_LISTS.get(_gm) or [None])[0] == _g:
            _gk = metric_identity(_g)
            _rest = [t for t in _gt if metric_identity(t) != _gk]
            if GEN_MODE == 'lock' or (_gt and metric_identity(_gt[0]) != _gk):
                _gt = ([_g] + _rest)[:25] if GEN_MODE == 'lock' else (_rest[:1] + [_g] + _rest[1:])[:25]
            GEN_TAGS[0] += 1
        _grows.append((_gm, ';'.join(_gt)))
    pd.DataFrame(_grows, columns=['molecule_id', 'smiles']).to_csv('submission.csv', index=False)
    json.dump(dict(applied=GEN_TAGS[0]), open(GEN_TAG_PATH, 'w'))
"""


def gen_top(data):
    """{mid: smiles} where engine 1's base top-1 (post-popularity, pre-merge) is a generated candidate."""
    out = {}
    for m, v in data["base"].items():
        if v[0] and str(v[4][0]).endswith("|gen"):
            out[str(m)] = v[0][0]
    return out


def load(panel, class3):
    d = S.VAL / panel
    if (d / "npx").exists():
        data = PR.load_npx_stage(d / "npx" / "stage_cache")
    else:
        data = PR.load_stage(d / "stage_cache", "dbdrop" in d.name)
    if class3:
        data, _, _ = C3.purge_pc(data)
    fp = S.CACHE / f"frag_all_{panel}.json"
    if not fp.exists():
        frag, _ = S.frag_module()
        S.load(panel, frag)
    return data, fp


def run(tag, panel, class3):
    data, frag_path = load(panel, class3)
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    gt = gen_top(data)
    gpath = S.CACHE / f"gentop_{tag}.json"
    gpath.write_text(json.dumps(gt))
    out = dict(panel=tag, molecules=len(truth), gen_top1=len(gt),
               gen_top1_correct=sum(1 for m, s in gt.items() if data["key"](s) == truth.get(m)))
    rr = {}
    for base in ("c027r", "e1all_lock"):
        for mode in (None, "lock", "r2"):
            name = base + ("" if mode is None else f"+gen{mode}")
            cells = S.cells_for(S.VARIANTS[base])
            cov, tags = S.CACHE / f"cov_gen_{tag}_{name}.json", S.CACHE / f"e2r2_gen_{tag}_{name}.json"
            gtag = S.CACHE / f"gtag_{tag}_{name}.json"
            cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                                f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
            cells["consensus"] += (f"\nGEN_MODE = {mode!r}\nGEN_TOP = json.load(open(r'{gpath}'))\nGEN_TAGS = [0]\n"
                                   f"GEN_TAG_PATH = r'{gtag}'\n" + GEN_BLOCK)
            sub, _, _ = PR.replay(data, "c009", cells)
            lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
            out[name], rr[name] = NV.score_lists(lists, truth, data["key"])
            if mode:
                out[name]["applied"] = json.loads(gtag.read_text())["applied"] if gtag.exists() else None
    for base in ("c027r", "e1all_lock"):
        for mode in ("lock", "r2"):
            name = f"{base}+gen{mode}"
            dl, lo, hi = PR.H.bootstrap_delta(rr[name], rr[base])
            diff = rr[name] - rr[base]
            out[f"{name}_vs_{base}"] = dict(delta=dl, ci=[lo, hi], wins=int((diff > 0).sum()), losses=int((diff < 0).sum()))
    return out


def main():
    extra = [(t, p, False) for t, p in (x.split("=", 1) for x in os.environ.get("GEN_EXTRA_PANELS", "").split(",") if x)]
    res = [run(*p) for p in PANELS + extra]
    verdict = {}
    for base in ("c027r", "e1all_lock"):
        for mode in ("lock", "r2"):
            name = f"{base}+gen{mode}"
            d = {r["panel"]: r[f"{name}_vs_{base}"] for r in res}
            ok = (d["npx-lib"]["delta"] >= -0.003 and d["f0-lib"]["delta"] >= -0.003
                  and d["f0-nospec"]["delta"] >= -0.003 and d["npx-class3"]["ci"][0] > 0)
            verdict[name] = dict(candidate=bool(ok), **{k: round(v["delta"], 4) for k, v in d.items()})
    out = dict(panels=res, verdict=verdict)
    dest = Path(os.environ.get("OUT", S.VAL / "gen_study.json"))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    main()
