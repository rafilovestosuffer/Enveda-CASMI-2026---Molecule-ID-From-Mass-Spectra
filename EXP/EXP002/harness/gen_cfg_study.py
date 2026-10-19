"""expA90: an engine-1 generator config X through the full child-028 / child-029 stacks. CPU replay, aggregates only.

    .venv/Scripts/python.exe EXP/EXP002/harness/gen_cfg_study.py [TAG]        # TAG = genB (default) | genF | genG

PRE-REGISTERED 16 Oct 2026 ~18:00 UTC, before any config-X GPU dump existed (D-2026-10-16-06).
Paired per molecule (the same 250 organizer NPX molecules), config X dump vs the production dump (config A):
  npx-dbdrop  : reports/val/enveda-exp002-npx-dbdrop-<TAG> vs enveda-exp002-npx-dbdrop-full   (class 2 PubChem-only)
  npx-class3  : the same two dumps with the truth also purged from PubChem (class3_study.purge_pc)  (class 3 simulation)
  npx-lib     : reports/val/enveda-exp002-npx-lib-<TAG> vs enveda-exp002-npx-lib-full         (class 1)
  nospece2    : APPROXIMATE, only when reports/val/enveda-exp002-npx-nospece2-ccby exists: engine-1 base lists of the
                expA84 CPU nospec kernel for X substituted into the nospece2 dump (engine 1 is identical in nospec and
                nospece2); candidates new to X have no forward-model scores (within-formula z 0) and their fragment
                scores are recomputed. Labelled approximate.
  nospece2 EXACT (amended 17 Oct 2026 02:40 UTC, before any config-X dump existed): when the full-pipeline nospece2 dump
                with X exists (reports/val/enveda-exp002-npx-nospece2-ccby-<TAG>, pushed 02:37 UTC on the idle Rafi slot),
                clause (iv) uses the paired X-vs-A comparison of the two real dumps; the approximate one is still reported.
Stacks: child-028 (e1all_lock), child-029 (e1all_lock + genr2), child-030 (e1all_lock + genlock, reported only).
RULE: child-031 = child-029 with generator X is a candidate iff (i) npx-class3 delta CI low > 0, (ii) npx-dbdrop delta
>= 0, (iii) npx-lib delta >= -0.003, (iv) nospece2 (approximate) delta >= -0.003 when it exists (else the rule waits for
it). The same reading is reported for child-028 + X. No pooled number decides (the hidden class mix is unknown).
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
import gen_study as GS  # noqa: E402

STACKS = (("c028", "e1all_lock", None), ("c029", "e1all_lock", "r2"), ("c030", "e1all_lock", "lock"))


def stack_rr(data, frag_path, tag, base, mode):
    """Per-molecule reciprocal ranks of one stack on one dump (molecule order = data['lab'].index)."""
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    cells = S.cells_for(S.VARIANTS[base])
    cov, tags, gtag = (S.CACHE / f"{p}_gcfg_{tag}.json" for p in ("cov", "e2r2", "gtag"))
    cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                        f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
    if mode:
        gpath = S.CACHE / f"gentop_gcfg_{tag}.json"
        gpath.write_text(json.dumps(GS.gen_top(data)))
        cells["consensus"] += (f"\nGEN_MODE = {mode!r}\nGEN_TOP = json.load(open(r'{gpath}'))\nGEN_TAGS = [0]\n"
                               f"GEN_TAG_PATH = r'{gtag}'\n" + GS.GEN_BLOCK)
    sub, _, _ = PR.replay(data, "c009", cells)
    lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
    _, rr = NV.score_lists(lists, truth, data["key"])
    return rr


def nospece2_pair(tag):
    """(data_A, frag_A, data_X, frag_X) for the approximate nospece2 comparison, or None if the dump is missing."""
    d = S.VAL / "enveda-exp002-npx-nospece2-ccby"
    if not (d / "npx" / "stage_cache" / "base.json").exists():
        return None
    cfg = {"genB": "B_parents12", "genC": "C_parents12_cap", "genD": "D_parents30", "genF": "F_B_fp6", "genG": "G_B_fp12"}[tag]
    src = S.VAL / {"genF": "enveda-exp002-genfpgen-nospec", "genG": "enveda-exp002-genfpgen-nospec",
                   "genD": "enveda-exp002-genparents-nospec"}.get(tag, "enveda-exp002-genrecall-nospec")
    gb = json.loads((src / f"genrecall_base_{cfg}.json").read_text(encoding="utf-8"))
    frag, _ = S.frag_module()
    a = PR.load_npx_stage(d / "npx" / "stage_cache")
    fa = S.CACHE / "frag_all_gcfg_nospece2_A.json"
    fa.write_text(json.dumps({str(k): v for k, v in S.npx_frag(a, "gcfg-nospece2-A", frag).items()}))
    x = PR.load_npx_stage(d / "npx" / "stage_cache")
    assert set(gb) == set(x["base"]), "nospec CPU base lists and the nospece2 dump hold different molecules"
    smap = {}
    for m, v in gb.items():
        x["base"][m] = [list(v[0]), list(v[1]), v[2], list(v[3]), list(v[4])]
        smap.update(zip(v[0], v[1]))
    old_sk = x["score_key"]
    x["score_key"] = lambda s, _o=old_sk, _m=smap: _m[s] if s in _m else _o(s)
    fx = S.CACHE / f"frag_all_gcfg_nospece2_{tag}.json"
    fx.write_text(json.dumps({str(k): v for k, v in S.npx_frag(x, f"gcfg-nospece2-{tag}", frag).items()}))
    return a, fa, x, fx


def compare(name, a, fa, x, fx, tag):
    out = {}
    for sname, base, mode in STACKS:
        ra = stack_rr(a, fa, f"{tag}_{name}_{sname}_A", base, mode)
        rx = stack_rr(x, fx, f"{tag}_{name}_{sname}_X", base, mode)
        dl, lo, hi = PR.H.bootstrap_delta(rx, ra)
        out[sname] = dict(mrr_A=float(ra.mean()), mrr_X=float(rx.mean()), delta=dl, ci=[lo, hi],
                          wins=int((rx > ra).sum()), losses=int((rx < ra).sum()))
    return out


def main():
    tag = (sys.argv[1:] or ["genB"])[0]
    res = {}
    for name, panel_x, panel_a, class3 in (("npx-dbdrop", f"enveda-exp002-npx-dbdrop-{tag}", "enveda-exp002-npx-dbdrop-full", False),
                                           ("npx-class3", f"enveda-exp002-npx-dbdrop-{tag}", "enveda-exp002-npx-dbdrop-full", True),
                                           ("npx-lib", f"enveda-exp002-npx-lib-{tag}", "enveda-exp002-npx-lib-full", False)):
        if not (S.VAL / panel_x / "npx" / "stage_cache" / "base.json").exists():
            res[name] = dict(missing=panel_x)
            continue
        a, fa = GS.load(panel_a, class3)
        x, fx = GS.load(panel_x, class3)
        assert list(a["lab"].index) == list(x["lab"].index), "panel molecules differ between the two dumps"
        res[name] = compare(name, a, fa, x, fx, tag)
    pair = nospece2_pair(tag)
    res["nospece2_approx"] = compare("nospece2", *pair, tag) if pair else dict(missing="enveda-exp002-npx-nospece2-ccby")
    px, pa = f"enveda-exp002-npx-nospece2-ccby-{tag}", "enveda-exp002-npx-nospece2-ccby"
    if all((S.VAL / p / "npx" / "stage_cache" / "base.json").exists() for p in (px, pa)):
        a, fa = GS.load(pa, False)
        x, fx = GS.load(px, False)
        assert list(a["lab"].index) == list(x["lab"].index), "nospece2 molecules differ between the two dumps"
        res["nospece2_exact"] = compare("nospece2x", a, fa, x, fx, tag)
    verdict = {}
    for sname in ("c028", "c029"):
        d = {k: v.get(sname) for k, v in res.items() if isinstance(v, dict) and sname in v}
        n2 = "nospece2_exact" if "nospece2_exact" in d else "nospece2_approx"
        need = ("npx-class3", "npx-dbdrop", "npx-lib", n2)
        if any(k not in d for k in need):
            verdict[sname] = dict(complete=False, have=sorted(d))
            continue
        ok = (d["npx-class3"]["ci"][0] > 0 and d["npx-dbdrop"]["delta"] >= 0 and d["npx-lib"]["delta"] >= -0.003
              and d[n2]["delta"] >= -0.003)
        verdict[sname] = dict(complete=True, candidate=bool(ok), nospece2_clause=n2,
                              **{k: round(v["delta"], 4) for k, v in d.items()})
    out = dict(rule="expA90 pre-registered 16 Oct 2026 (docstring)", tag=tag, panels=res, verdict=verdict)
    dest = Path(os.environ.get("OUT", S.VAL / f"gen_cfg_study_{tag}.json"))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    main()
