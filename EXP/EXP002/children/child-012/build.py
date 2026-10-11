"""child-012: one-knob public ladder on child-009 (the stacked public base). Engine-level knobs cannot be ranked
offline (forked engine-1 models saw ~all train structures; memory enveda-harness-leak), so each variant changes one
constant and is decided by its public score against child-009.

    python EXP/EXP002/children/child-012/build.py ALPHA 0.85
    python EXP/EXP002/children/child-012/build.py FUSE_N 120
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c009_mfcb_fuse80_iceonly/enveda-exp002-c009-mfcb-fuse80-iceonly.ipynb"
KNOBS = {  # name -> (exact source text in child-009, template)
    "ALPHA": ("ALPHA, KRR = 0.6, 3.0", "ALPHA, KRR = {v}, 3.0   # child-012 (child-009: 0.6)"),
    "KRR": ("ALPHA, KRR = 0.6, 3.0", "ALPHA, KRR = 0.6, {v}   # child-012 (child-009: 3.0)"),
    "FUSE_N": ("FUSE_N = 80   # child-009", "FUSE_N = {v}   # child-012 (child-009: 80); child-009"),
    "S_TAU": ("S_TAU, POP_TAU = 6.0, 5.0", "S_TAU, POP_TAU = {v}, 5.0   # child-012 (child-009: 6.0)"),
    "POP_TAU": ("S_TAU, POP_TAU = 6.0, 5.0", "S_TAU, POP_TAU = 6.0, {v}   # child-012 (child-009: 5.0)"),
    "REL_PROMO": ("or (rel > 250.0):", "or (rel > {v}):   # child-012 (child-009: 250.0)"),
}


def main(name, value):
    old, tmpl = KNOBS[name]
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    hits = sum("".join(c["source"]).count(old) for c in nb["cells"] if c["cell_type"] == "code")
    assert hits == 1, (old, hits)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            c["source"] = ["".join(c["source"]).replace(old, tmpl.format(v=value))]
            compile("".join(c["source"]), name, "exec")
    tag = f"{name.lower().replace('_', '')}{value.replace('.', 'p')}"
    slug = f"enveda-exp002-c012-c009-{tag}"
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": [f"child-012: child-009 with {name} = {value}."]})
    out = ROOT / f"EXP/EXP002/kernels/c012_c009_{tag}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
