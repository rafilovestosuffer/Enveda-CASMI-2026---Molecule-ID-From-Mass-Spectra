"""child-036 = child-027 + engine-1 generator config X (default D: 30 spectral parents, min sim 0.15, <= 60 per parent,
<= 600 products; expA86 / gen_select).

    .venv/Scripts/python.exe EXP/EXP002/children/child-036/build.py [D]

Changes vs child-027 (asserted; every other cell byte-identical): cell 0 header; the engine cell's EngineCfg line
(EXP/EXP002/patches/gen_patch.py, the same values as the CPU kernels and the genD NPX dumps). No cell is inserted for D.
Output: EXP/EXP002/kernels/c036_c027_gen<x>/ (Rafi id) and tmp/c036_c027_gen<x>_rhrh/ (rhrh id).
Use: a commit smoke only after harness/gen_cfg_c027_study.py gen<X> (expA102, pre-registered 17 Oct ~10:45 UTC) reports
child-027 + X as a candidate; a submit only through submit_gate.py.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c027_c026_fraggap/enveda-exp002-c027-c026-fraggap.ipynb"
_s = importlib.util.spec_from_file_location("gen_patch_c036", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_s)
_s.loader.exec_module(GP)


def build(cfg="D", out_root=ROOT):
    assert "fp_k" not in GP.CONFIGS[cfg], "child-036 supports spectral-parent configs only (no inserted cell)"
    src = lambda c: "".join(c["source"])
    before = json.loads(SRC.read_text(encoding="utf-8"))
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    inserted = GP.apply(nb, cfg)
    assert inserted == 0
    nb["cells"][0]["source"] = (f"child-036: child-027 + engine-1 generator config {cfg} {GP.CONFIGS[cfg]} "
                                "(expA86 / expA102). Everything else is child-027.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    eng = [i for i, c in enumerate(before["cells"]) if GP.ANCHOR in src(c)]
    assert len(eng) == 1
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) and changed == [0, eng[0]], changed
    assert f"# generator config {cfg} (expA84/86/89)" in src(nb["cells"][eng[0]])
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    slug = f"enveda-exp002-c036-c027-gen{cfg.lower()}"     # Kaggle slugs are lowercase
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
    outs = []
    for owner, d in (("rafiurrahman01", out_root / f"EXP/EXP002/kernels/c036_c027_gen{cfg.lower()}"),
                     ("rhrhrhrhrh", out_root / f"tmp/c036_c027_gen{cfg.lower()}_rhrh")):
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    cfg = sys.argv[1] if len(sys.argv) > 1 else "D"
    outs, changed = build(cfg)
    print(f"child-036 (config {cfg}) built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed)
