"""child-042 = child-040 (c027 + expA105 no-PubChem-switch arbiter + genr2) + engine-1 generator config D, with the
arbiter refit on the config-D panels. A PUBLIC MEASUREMENT of config D on the child-040 stack, not a final-pick candidate
by its panel rule.

    .venv/Scripts/python.exe EXP/EXP002/children/child-042/build.py   # needs child-042/arbiter_model.json
        (ARB_BASE_VARIANT=c027r ARB_TAG=genD ARB_MODEL_OUT=EXP/EXP002/children/child-042/arbiter_model.json arbiter_fit.py)

Evidence (expA109, harness/c040_genD_study.py, pre-registered): child-040 on D vs on A: NPX lib -0.0083 (3W/10L, RULE
FAIL), nospece2 -0.0009 (5W/6L), NPX dbdrop +0.0329, class-3 sim +0.1131 [+0.0763,+0.1530] (57W/5L). Reading fixed in
DECISION_LOG D-2026-10-17-06 before any public score: compared with child-040 on the same day; it can enter only Pick B
(the bold pick) and only if it beats child-040 by >= 2 public molecules.
Built by running children/child-040/build.py into a scratch folder with this model, then gen_patch.apply(nb, "D") on the
engine line (no inserted cell for D) and a new header / slug. Outputs: EXP/EXP002/kernels/c042_c040_gend/ (Rafi id),
tmp/c042_c040_gend_rhrh/ (rhrh id). Parity: arbiter_parity.py with ARB_NOC=1 ARB_GENR2=1 ARB_TAG=genD.
"""
from __future__ import annotations

import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MODEL = Path(__file__).resolve().parent / "arbiter_model.json"
_s = importlib.util.spec_from_file_location("c040_for_c042", ROOT / "EXP/EXP002/children/child-040/build.py")
C40 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C40)
_g = importlib.util.spec_from_file_location("gen_patch_c042", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_g)
_g.loader.exec_module(GP)


def build(out_root=ROOT, model_path=MODEL):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    assert "panels genD" in model.get("rule", "") and "c027r" in model["rule"], "child-042 needs the genD refit"
    src = lambda c: "".join(c["source"])
    with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as td:
        outs40, _ = C40.build(out_root=Path(td), model_path=model_path)
        nb40 = json.loads(next(outs40[0].glob("*.ipynb")).read_text(encoding="utf-8"))
    nb = json.loads(json.dumps(nb40))
    assert GP.apply(nb, "D") == 0
    eng = [i for i, (a, b) in enumerate(zip(nb40["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(eng) == 1 and "# generator config D (expA84/86/89)" in src(nb["cells"][eng[0]]), eng
    h = src(nb["cells"][0])
    assert h.startswith("child-040:")
    nb["cells"][0]["source"] = ("child-042: child-040 + engine-1 generator config D " + json.dumps(GP.engine_kwargs("D"))
                                + " with the arbiter refit on the config-D panels (expA109; public measurement of D, Pick B only "
                                "under D-2026-10-17-06).\n\n" + h).splitlines(keepends=True)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((C40.C33.SRC.parent / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-c042-c040-gend"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / "EXP/EXP002/kernels/c042_c040_gend"),
                     ("rhrhrhrhrh", out_root / "tmp/c042_c040_gend_rhrh")):
        e1ds = C40.C33.E1_DS if owner == "rafiurrahman01" else "rhrhrhrhrh/enveda-glacier-ft"
        ds = [x for x in meta["dataset_sources"] if not x.endswith("/enveda-glacier-ft")] + [e1ds]
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", dataset_sources=ds)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, eng


if __name__ == "__main__":
    outs, eng = build()
    print("child-042 built ->", [str(o.relative_to(ROOT)) for o in outs], "| engine cell patched", eng)
