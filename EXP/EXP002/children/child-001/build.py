"""child-001: the submitted v18 fork (c001, public 0.433) with ONE change, the engine-2 fusion weight ALPHA.

    python EXP/EXP002/children/child-001/build.py 0.0      # -> EXP/EXP002/kernels/c001a_alpha0p0/

Everything else is byte-identical to EXP/EXP002/kernels/c001_v18_fork. Internet off, GPU, private.
Submit only after the harness replay picks ALPHA and scripts/submit_gate.py passes (CLAUDE.md, 2 gated submits/day).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = ROOT / "EXP" / "EXP002" / "kernels" / "c001_v18_fork"
OLD = "ALPHA, KRR = 0.6, 3.0"


def build(alpha: float) -> Path:
    meta = json.loads((BASE / "kernel-metadata.json").read_text(encoding="utf-8"))
    nb = json.loads((BASE / meta["code_file"]).read_text(encoding="utf-8"))
    hits = 0
    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        cell.update(outputs=[], execution_count=None)
        src = "".join(cell["source"])
        if OLD in src:
            hits += src.count(OLD)
            cell["source"] = [src.replace(OLD, f"ALPHA, KRR = {alpha!r}, 3.0   # child-001 (was 0.6)")]
    if hits != 1:
        raise SystemExit(f"expected exactly one '{OLD}', found {hits}")
    tag = f"{alpha:.1f}".replace(".", "p")
    slug = f"enveda-exp002-c001a-alpha{tag}"
    out = ROOT / "EXP" / "EXP002" / "kernels" / f"c001a_alpha{tag}"
    out.mkdir(parents=True, exist_ok=True)
    code_file = f"{slug}.ipynb"
    (out / code_file).write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=code_file,
                enable_internet=False, is_private=True)
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: build.py ALPHA")
    print("built", build(float(sys.argv[1])))
