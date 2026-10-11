"""child-011: child-009 (nursrijan 0.435 overlay + samanyu fuse 80 + ICE-only) + child-006's S1 PubChem-tier ranker
(numpy trees, rafiurrahman01/enveda-s1-ranker). The S1 patches are taken from child-006/build.py unchanged
(its v18_child.build call is intercepted) and applied exact-once to the built child-009 notebook.

    python EXP/EXP002/children/child-011/build.py
"""

import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "EXP/EXP002/children"))
import v18_child  # noqa: E402

SRC = ROOT / "EXP/EXP002/kernels/c009_mfcb_fuse80_iceonly/enveda-exp002-c009-mfcb-fuse80-iceonly.ipynb"
SLUG = "enveda-exp002-c011-c009-s1"
_cap = {}
v18_child.build = lambda slug, patches, extra=(), append_cells=(): _cap.update(patches=patches, extra=list(extra))
runpy.run_path(str(ROOT / "EXP/EXP002/children/child-006/build.py"), run_name="__main__")


def main():
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    for old, new in _cap["patches"]:
        hits = sum("".join(c["source"]).count(old) for c in nb["cells"] if c["cell_type"] == "code")
        assert hits == 1, (old[:70], hits)
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                c["source"] = ["".join(c["source"]).replace(old, new)]
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": [__doc__]})
    out = ROOT / "EXP/EXP002/kernels/c011_c009_s1"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb",
                dataset_sources=sorted(set(meta["dataset_sources"]) | set(_cap["extra"])))
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", out)


if __name__ == "__main__":
    main()
