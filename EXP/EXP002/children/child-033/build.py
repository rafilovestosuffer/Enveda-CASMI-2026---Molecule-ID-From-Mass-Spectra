"""child-033 = child-027 + E1 inference (scores only, NO E1 in any rerank) + the expA99 class-aware rank-1 arbiter.

    .venv/Scripts/python.exe EXP/EXP002/children/child-033/build.py     # needs child-033/arbiter_model.json (c027r refit)

Changes vs child-027 (asserted; every other cell byte-identical):
  (1) stage cell: child-028's E1 inference block (built exactly as children/child-028/build.py builds it: child-020's
      block relabelled child-028, all adducts, 1800 s budget) before the base-list loop, followed by child-032's snapshot
      block (ARB_BASE / ARB_PC / ARB_ENG at the NPX dump point). E1_SCORES feeds ONLY the arbiter's z_e1 features; the
      metric-fusion and consensus cells are child-027's (no E1 rerank: expA99, avoiding child-028's in-pool cost);
  (2) child-032's ARB cell (same code) as the final cell, with the model refit on the c027r base
      (harness/arbiter_fit.py with ARB_BASE_VARIANT=c027r);
  (3) kernel metadata: + rafiurrahman01/enveda-glacier-ft (E1 checkpoint and runner).
Outputs: EXP/EXP002/kernels/c033_c027_arbiter/ (Rafi id) and tmp/c033_c027_arbiter_rhrh/.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c027_c026_fraggap/enveda-exp002-c027-c026-fraggap.ipynb"
C20 = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc/enveda-exp002-c020-c015-e1pc.ipynb"
MODEL = Path(__file__).resolve().parent / "arbiter_model.json"
E1_DS = "rafiurrahman01/enveda-glacier-ft"
LOOP = "for m in list(BASE):\n"
_s = importlib.util.spec_from_file_location("c032_for_c033", ROOT / "EXP/EXP002/children/child-032/build.py")
C32 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C32)


def e1_block():
    """child-028's E1 inference block, built exactly as children/child-028/build.py does."""
    src = lambda c: "".join(c["source"])
    c20 = [src(c) for c in json.loads(C20.read_text(encoding="utf-8"))["cells"] if c["cell_type"] == "code"]
    stage20 = [s for s in c20 if "def gl_of(m):" in s]
    assert len(stage20) == 1
    e1 = stage20[0][stage20[0].index("# ---- child-020:"):stage20[0].index("# ---- child-015:")]
    assert e1.count("E1_SCORES = gl_fuse.run_gl(E1_PKG") == 1 and "C20_W_E1, E1_SCORES = 1.0, {}\n" in e1
    e1 = (e1.replace("# ---- child-020: GLACIER-E1 (timsTOF fine-tune) on every adduct, for the PubChem reorder only",
                     "# ---- child-028: GLACIER-E1 (timsTOF fine-tune) on every adduct, for the final-list rerank (expA72)")
            .replace("C20_W_E1, E1_SCORES = 1.0, {}\n", "E1_SCORES = {}\n")
            .replace("'child-020 E1 input molecules'", "'child-028 E1 input molecules'")
            .replace("'child-020 E1 molecules scored'", "'child-028 E1 molecules scored'")
            .replace("'child-020 E1 FAILED -> child-015 behaviour:'", "'child-028 E1 FAILED -> child-027 behaviour:'")
          + "# ---- end child-028 E1\n")
    assert "child-020" not in e1 and "C20_W_E1" not in e1
    return e1


def build(out_root=ROOT, model_path=MODEL):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    assert "c027r" in model.get("rule", ""), "child-033 needs the c027r-base refit (arbiter_fit.py, ARB_BASE_VARIANT=c027r)"
    src = lambda c: "".join(c["source"])
    before = json.loads(SRC.read_text(encoding="utf-8"))
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    stage = [i for i in code if "def gl_of(m):" in src(nb["cells"][i])]
    assert len(stage) == 1
    s = src(nb["cells"][stage[0]])
    assert s.count(LOOP) == 1 and "E1_SCORES" not in s
    nb["cells"][stage[0]]["source"] = s.replace(LOOP, e1_block() + C32.SNAP + LOOP).splitlines(keepends=True)
    assert "e2r2" in src(nb["cells"][code[-1]]).lower(), "parent's last code cell must be the E2R2 cell"
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=C32.ARB_CELL.replace("__MODEL__", json.dumps(model)).splitlines(keepends=True)))
    nb["cells"][0]["source"] = ("child-033: child-027 + E1 inference (arbiter features only) + the expA99 class-aware "
                                "rank-1 arbiter (DELTA 0.10). Everything else is child-027.\n\n"
                                + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) + 1 and changed == [0, stage[0]], changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-c033-c027-arbiter"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / "EXP/EXP002/kernels/c033_c027_arbiter"),
                     ("rhrhrhrhrh", out_root / "tmp/c033_c027_arbiter_rhrh")):
        ds = list(meta["dataset_sources"])
        e1ds = E1_DS if owner == "rafiurrahman01" else "rhrhrhrhrh/enveda-glacier-ft"
        ds = [x for x in ds if not x.endswith("/enveda-glacier-ft")] + [e1ds]
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", dataset_sources=ds)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    outs, changed = build()
    print("child-033 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed, "+ final ARB cell")
