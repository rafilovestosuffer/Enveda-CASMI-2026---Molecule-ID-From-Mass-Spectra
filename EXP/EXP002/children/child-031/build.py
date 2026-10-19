"""child-031 = child-029 + an engine-1 generator config X (more generator parents; expA84 / expA86 / expA89).

    .venv/Scripts/python.exe EXP/EXP002/children/child-031/build.py B|C|D|F|G

Changes vs child-029 (asserted; every other cell byte-identical): cell 0 header; the engine cell's EngineCfg line
(EXP/EXP002/patches/gen_patch.py, the same values as the CPU kernels); for F / G one inserted code cell right after the
engine cell (fingerprint parents, FPGEN_PATCH). Output: EXP/EXP002/kernels/c031_c029_gen<X>/ (Rafi id) and
tmp/c031_c029_gen<X>_rhrh/ (rhrh id + the team's E1 dataset copy).
Use: a commit smoke only after harness/gen_cfg_study.py gen<X> (expA90, pre-registered) reports child-029 + X as a
candidate; a submit only through submit_gate.py and the 2/day cap.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c029_c028_genr2/enveda-exp002-c029-c028-genr2.ipynb"
_s = importlib.util.spec_from_file_location("gen_patch_c031", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_s)
_s.loader.exec_module(GP)


def build(cfg, out_root=ROOT):
    src = lambda c: "".join(c["source"])
    before = json.loads(SRC.read_text(encoding="utf-8"))
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    inserted = GP.apply(nb, cfg)
    nb["cells"][0]["source"] = (f"child-031: child-029 + engine-1 generator config {cfg} {GP.CONFIGS[cfg]} "
                                "(expA84/86/89). Everything else is child-029.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    eng = [i for i, c in enumerate(before["cells"]) if GP.ANCHOR in src(c)]
    assert len(eng) == 1
    after = [c for k, c in enumerate(nb["cells"]) if not (inserted and k == eng[0] + 1)]
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], after)) if a["source"] != b["source"]]
    assert len(after) == len(before["cells"]) and changed == [0, eng[0]], changed
    if inserted:
        assert src(nb["cells"][eng[0] + 1]).startswith("# ---- expA89")
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    slug = f"enveda-exp002-c031-c029-gen{cfg.lower()}"     # Kaggle slugs are lowercase
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
    outs = []
    for owner, d in (("rafiurrahman01", out_root / f"EXP/EXP002/kernels/c031_c029_gen{cfg}"),
                     ("rhrhrhrhrh", out_root / f"tmp/c031_c029_gen{cfg}_rhrh")):
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
        if owner == "rhrhrhrhrh":
            m["dataset_sources"] = [x.replace("rafiurrahman01/enveda-glacier-ft", "rhrhrhrhrh/enveda-glacier-ft")
                                    for x in meta["dataset_sources"]]
            assert "rhrhrhrhrh/enveda-glacier-ft" in m["dataset_sources"]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed, inserted


if __name__ == "__main__":
    cfg = sys.argv[1] if len(sys.argv) > 1 else "B"
    outs, changed, ins = build(cfg)
    print(f"child-031 (config {cfg}) built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed,
          "| inserted fp cell" if ins else "")
