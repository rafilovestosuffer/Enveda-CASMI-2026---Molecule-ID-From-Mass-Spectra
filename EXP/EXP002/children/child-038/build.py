"""child-038 = child-033 with the expA105 switch filter: the arbiter may move to rank 1 only a candidate that is NOT in the
PubChem list (a pool or generated structure; rk_pc > 25).

    .venv/Scripts/python.exe EXP/EXP002/children/child-038/build.py      # uses child-033/arbiter_model.json (c027r refit)

Why: the 17 Oct public probes (reports/val/probe_read.json) killed the PubChem-lead mechanism (pclock 0.307 vs final
0.393, e2swap 0.322) while the generated-head mechanism held (genlock 0.401). expA105 (harness/arbiter_noc_study.py,
pre-registered before the probes) PASSES: vs c027r NPX lib +0.0007, nospece2 +0.0173 [+0.0013,+0.0353], NPX dbdrop
-0.0001, class-3 sim +0.1026 [+0.0743,+0.1325].
Built from child-027 exactly like child-033 (E1 inference block for the z_e1 feature + snapshot before the base-list
loop, the arbiter as the final cell, E1 dataset attached, same model file) except one exact edit in the ARB cell: the
running best candidate is updated only for candidates that are not F and have rk_pc > 25. The switch condition
(best prob - F prob > DELTA 0.10) is unchanged. child-033 / child-035 folders are not touched.
Outputs: EXP/EXP002/kernels/c038_c027_arbnoc/ (Rafi id), tmp/c038_c027_arbnoc_rhrh/. Parity: arbiter_parity.py, ARB_NOC=1.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_s = importlib.util.spec_from_file_location("c033_for_c038", ROOT / "EXP/EXP002/children/child-033/build.py")
C33 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C33)
PC_MAX_RANK = 25
OLD_BEST = "            if _best is None or _prob > _best[1]:\n                _best = (_k, _prob, _s)\n"
NEW_BEST = (f"            if _k != _fk and r['rk_pc'] > {PC_MAX_RANK} and (_best is None or _prob > _best[1]):"
            "   # child-038 (expA105): no PubChem-list switch targets\n"
            "                _best = (_k, _prob, _s)\n")
OLD_PRINT = "print('ARB_APPLIED', json.dumps(dict(molecules=_an, changed_top1=_ach, delta=_AD)), flush=True)"
NEW_PRINT = ("print('ARB_APPLIED', json.dumps(dict(molecules=_an, changed_top1=_ach, delta=_AD, "
             f"switch_filter='not F and rk_pc > {PC_MAX_RANK}')), flush=True)")


def noc_cell():
    c = C33.C32.ARB_CELL
    assert c.count(OLD_BEST) == 1 and c.count(OLD_PRINT) == 1
    return (c.replace(OLD_BEST, NEW_BEST).replace(OLD_PRINT, NEW_PRINT)
             .replace("# ---- child-032 (expA96): class-aware rank-1 arbiter",
                      "# ---- child-038 (expA105; child-032 cell, switch targets outside the PubChem list): class-aware rank-1 arbiter"))


def build(out_root=ROOT, model_path=C33.MODEL):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    assert "c027r" in model.get("rule", ""), "child-038 needs the c027r-base refit"
    src = lambda c: "".join(c["source"])
    before = json.loads(C33.SRC.read_text(encoding="utf-8"))
    nb = json.loads(C33.SRC.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    stage = [i for i in code if "def gl_of(m):" in src(nb["cells"][i])]
    assert len(stage) == 1
    s = src(nb["cells"][stage[0]])
    assert s.count(C33.LOOP) == 1 and "E1_SCORES" not in s
    nb["cells"][stage[0]]["source"] = s.replace(C33.LOOP, C33.e1_block() + C33.C32.SNAP + C33.LOOP).splitlines(keepends=True)
    assert "e2r2" in src(nb["cells"][code[-1]]).lower()
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=noc_cell().replace("__MODEL__", json.dumps(model)).splitlines(keepends=True)))
    nb["cells"][0]["source"] = ("child-038: child-027 + E1 inference (arbiter features only) + the expA99 arbiter whose rank-1 "
                                "switch may only pick a pool / generated structure (expA105; DELTA 0.10). Everything else "
                                "is child-027.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) + 1 and changed == [0, stage[0]], changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((C33.SRC.parent / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-c038-c027-arbnoc"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / "EXP/EXP002/kernels/c038_c027_arbnoc"),
                     ("rhrhrhrhrh", out_root / "tmp/c038_c027_arbnoc_rhrh")):
        e1ds = C33.E1_DS if owner == "rafiurrahman01" else "rhrhrhrhrh/enveda-glacier-ft"
        ds = [x for x in meta["dataset_sources"] if not x.endswith("/enveda-glacier-ft")] + [e1ds]
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", dataset_sources=ds)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    outs, changed = build()
    print("child-038 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed, "+ final ARB(noc) cell")
