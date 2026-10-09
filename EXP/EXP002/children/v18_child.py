"""Build a v18-fork child kernel: the submitted c001 notebook plus a list of exact-once text patches.

Every child also gets the metric RDKit pin (wheel chosen by name, not glob order, then an assert), because v18 took
whl[0] of an unsorted glob and only loaded 2026.03.3 by luck of the mount order (found 9 Oct 2026).
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "EXP" / "EXP002" / "kernels" / "c001_v18_fork"
WHL_OLD = "whl = [w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w]"
WHL_NEW = ("whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w], "
           "key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))   # ours: the metric pin first")
PIN_OLD = "import rdkit; print('rdkit', rdkit.__version__)"
PIN_NEW = ("import rdkit; print('rdkit', rdkit.__version__)\n"
           "assert rdkit.__version__ == '2026.03.3', 'metric is pinned to RDKit 2026.03.3'   # ours")


def build(slug: str, patches: list[tuple[str, str]], extra_datasets: list[str] = (),
          append_cells: list[str] = ()) -> Path:
    """append_cells: code cells added at the very end (after submission.csv is written), e.g. a post-processing step."""
    meta = json.loads((BASE / "kernel-metadata.json").read_text(encoding="utf-8"))
    nb = json.loads((BASE / meta["code_file"]).read_text(encoding="utf-8"))
    for src in append_cells:
        nb["cells"].append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                            "source": [src]})
    for old, new in [(WHL_OLD, WHL_NEW), (PIN_OLD, PIN_NEW)] + list(patches):
        hits = 0
        for cell in nb["cells"]:
            if cell["cell_type"] != "code":
                continue
            src = "".join(cell["source"])
            if old in src:
                hits += src.count(old)
                cell["source"] = [src.replace(old, new)]
        if hits != 1:
            raise SystemExit(f"patch target must occur exactly once, found {hits}: {old[:90]!r}")
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            cell.update(outputs=[], execution_count=None)
            compile("".join(cell["source"]), slug, "exec")
    out = ROOT / "EXP" / "EXP002" / "kernels" / slug.replace("enveda-exp002-", "").replace("-", "_")
    out.mkdir(parents=True, exist_ok=True)
    code_file = f"{slug}.ipynb"
    (out / code_file).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=code_file,
                enable_internet=False, is_private=True)
    meta["dataset_sources"] = list(dict.fromkeys(list(meta.get("dataset_sources", [])) + list(extra_datasets)))
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return out
