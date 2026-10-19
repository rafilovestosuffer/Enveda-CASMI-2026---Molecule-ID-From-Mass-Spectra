"""child-046 = child-028 (c027 + E1 final-list rerank) + child-040's mechanism: the expA105 no-PubChem-switch arbiter and
child-029's genr2 cell after it. Built 17 Oct, BEFORE the 18 Oct probe reading, as the pre-registered branch of
DECISION_LOG D-2026-10-17-05 (c): it is smoked only if probe-final-c027 (child-027 top-1) <= 0.385, i.e. E1's final-list
rerank helps at rank 1 on the real test; then it is a public calibration next to child-040, not a panel-rule candidate
(child-028 failed its famous nospece2 gate).

    .venv/Scripts/python.exe EXP/EXP002/children/child-046/build.py      # uses child-032/arbiter_model.json (e1all_lock refit)

Changes vs child-028 (asserted; every other cell byte-identical): cell 0 header; the stage cell (child-032's snapshot
right after '# ---- end child-028 E1'); the base-list cell (child-029's GEN_LINE after BASE_TAIL_CANDIDATES); two final
cells after E2R2: child-038's ARB(noc) cell with child-032's model, then child-029's GEN(r2) cell.
Outputs: EXP/EXP002/kernels/c046_c028_arbnoc_genr2/ (Rafi id), tmp/c046_c028_arbnoc_genr2_rhrh/.
Parity: harness/arbiter_parity.py with ARB_BASE_VARIANT=e1all_lock ARB_NOC=1 ARB_GENR2=1 and child-032's model.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_s = importlib.util.spec_from_file_location("c040_for_c046", ROOT / "EXP/EXP002/children/child-040/build.py")
C40 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C40)
C32 = C40.C33.C32
SRC = C32.SRC                                   # child-028 notebook
MODEL = ROOT / "EXP/EXP002/children/child-032/arbiter_model.json"


def build(out_root=ROOT, model_path=MODEL):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    r = model.get("rule", "")
    assert r.startswith("expA96") and "c027r" not in r and "genD" not in r, "child-046 needs the default e1all_lock-base refit (child-032 model)"
    src = lambda c: "".join(c["source"])
    before = json.loads(SRC.read_text(encoding="utf-8"))
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    snap = [i for i in code if C32.ANCHOR in src(nb["cells"][i])]
    base_i = [i for i in code if C40.TAIL in src(nb["cells"][i])]
    assert len(snap) == 1 and len(base_i) == 1 and snap[0] != base_i[0]
    s = src(nb["cells"][snap[0]])
    assert s.count(C32.ANCHOR) == 1
    nb["cells"][snap[0]]["source"] = s.replace(C32.ANCHOR, C32.ANCHOR + C32.SNAP).splitlines(keepends=True)
    b = src(nb["cells"][base_i[0]])
    assert b.count(C40.TAIL) == 1
    nb["cells"][base_i[0]]["source"] = b.replace(C40.TAIL, C40.TAIL + C40.GEN_LINE).splitlines(keepends=True)
    assert "e2r2" in src(nb["cells"][code[-1]]).lower()
    noc = C40.C38.noc_cell().replace("__MODEL__", json.dumps(model))
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=noc.splitlines(keepends=True)))
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=C40.K29["GEN_CELL"].format(num="046", rank=2, mode="r2").splitlines(keepends=True)))
    nb["cells"][0]["source"] = ("child-046: child-028 (E1 final-list rerank) + the expA105 arbiter (rank-1 switch only to pool / "
                                "generated structures; child-032 model) + engine 1's generated top-1 at rank 2. Public "
                                "calibration branch of D-2026-10-17-05 (c).\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b2) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b2["source"]]
    assert len(nb["cells"]) == len(before["cells"]) + 2 and changed == sorted([0, snap[0], base_i[0]]), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-c046-c028-arbnoc-genr2"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / "EXP/EXP002/kernels/c046_c028_arbnoc_genr2"),
                     ("rhrhrhrhrh", out_root / "tmp/c046_c028_arbnoc_genr2_rhrh")):
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
        if owner == "rhrhrhrhrh":
            m["dataset_sources"] = [x.replace("rafiurrahman01/enveda-glacier-ft", "rhrhrhrhrh/enveda-glacier-ft")
                                    for x in meta["dataset_sources"]]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    outs, changed = build()
    print("child-046 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed, "+ ARB(noc) + GEN(r2) cells")
