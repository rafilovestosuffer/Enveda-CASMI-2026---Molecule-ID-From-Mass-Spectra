"""child-040 = child-038 (no-PubChem-switch arbiter) + child-029's genr2 cell after it (expA107 composition).

    .venv/Scripts/python.exe EXP/EXP002/children/child-040/build.py      # uses child-033/arbiter_model.json (c027r refit)

expA107 (harness/arbiter_noc_genr2_study.py, pre-registered) PASSES vs c027r: NPX lib +0.0007, nospece2 +0.0173,
NPX dbdrop +0.0099 (genr2 adds +0.010 over child-038, 16 molecules), class-3 sim +0.1026.
Built from child-027 exactly like child-038 (E1 inference block for the z_e1 feature + snapshot before the base-list
loop, the ARB(noc) cell, E1 dataset attached) plus child-029's two edits, copied verbatim from children/child-029/build.py
by static read: GEN_LINE after BASE_TAIL_CANDIDATES in the base-list cell (records engine 1's generated base top-1) and
the GEN cell (mode r2) as the LAST cell, after the ARB cell. Order = the study's composition.
Outputs: EXP/EXP002/kernels/c040_c027_arbnoc_genr2/ (Rafi id), tmp/c040_c027_arbnoc_genr2_rhrh/.
Parity: harness/arbiter_parity.py with ARB_NOC=1 ARB_GENR2=1.
"""
from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_s = importlib.util.spec_from_file_location("c038_for_c040", ROOT / "EXP/EXP002/children/child-038/build.py")
C38 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C38)
C33 = C38.C33


def _c029_constants():
    tree = ast.parse((ROOT / "EXP/EXP002/children/child-029/build.py").read_text(encoding="utf-8"))
    out = {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                and n.targets[0].id in ("TAIL", "GEN_LINE", "GEN_CELL"):
            out[n.targets[0].id] = ast.literal_eval(n.value)
    assert set(out) == {"TAIL", "GEN_LINE", "GEN_CELL"}, sorted(out)
    return out


K29 = _c029_constants()
TAIL, GEN_LINE = K29["TAIL"], K29["GEN_LINE"]
GEN_CELL_R2 = K29["GEN_CELL"].format(num="040", rank=2, mode="r2")


def build(out_root=ROOT, model_path=C33.MODEL):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    assert "c027r" in model.get("rule", ""), "child-040 needs the c027r-base refit"
    src = lambda c: "".join(c["source"])
    before = json.loads(C33.SRC.read_text(encoding="utf-8"))
    nb = json.loads(C33.SRC.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    stage = [i for i in code if "def gl_of(m):" in src(nb["cells"][i])]
    base_i = [i for i in code if TAIL in src(nb["cells"][i])]
    assert len(stage) == 1 and len(base_i) == 1 and base_i[0] != stage[0]
    s = src(nb["cells"][stage[0]])
    assert s.count(C33.LOOP) == 1 and "E1_SCORES" not in s
    nb["cells"][stage[0]]["source"] = s.replace(C33.LOOP, C33.e1_block() + C33.C32.SNAP + C33.LOOP).splitlines(keepends=True)
    b = src(nb["cells"][base_i[0]])
    assert b.count(TAIL) == 1
    nb["cells"][base_i[0]]["source"] = b.replace(TAIL, TAIL + GEN_LINE).splitlines(keepends=True)
    assert "e2r2" in src(nb["cells"][code[-1]]).lower()
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=C38.noc_cell().replace("__MODEL__", json.dumps(model)).splitlines(keepends=True)))
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=GEN_CELL_R2.splitlines(keepends=True)))
    nb["cells"][0]["source"] = ("child-040: child-027 + E1 inference (arbiter features only) + the expA105 arbiter (rank-1 switch "
                                "only to pool / generated structures) + engine 1's generated top-1 at rank 2 (child-029 "
                                "cell; expA107). Everything else is child-027.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b2) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b2["source"]]
    assert len(nb["cells"]) == len(before["cells"]) + 2 and changed == sorted([0, stage[0], base_i[0]]), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((C33.SRC.parent / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-c040-c027-arbnoc-genr2"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / "EXP/EXP002/kernels/c040_c027_arbnoc_genr2"),
                     ("rhrhrhrhrh", out_root / "tmp/c040_c027_arbnoc_genr2_rhrh")):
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
    print("child-040 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed, "+ ARB(noc) + GEN(r2) cells")
