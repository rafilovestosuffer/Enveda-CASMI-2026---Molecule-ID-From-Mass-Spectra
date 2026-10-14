"""child-022: child-020 + PubChem depth 25 -> 100 (ranks 26-100 scored by pretrained GLACIER [M+H]+ and E1). No gate.

Same deep-candidate patch as child-019 (leak-free fwd_hold_d100, 1,000 HOLD-180 molecules: production-feasible
ICE25 + GL100 + E1-100 vs depth 25 = +0.0177 [+0.0100, +0.0254] PubChem-list MRR; truth in final 25: 691 -> 719),
applied on the child-020 parent instead of the gated child-018 chain. Single change vs child-020.

    python EXP/EXP002/children/child-022/build.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


c19 = _load("c19_build", ROOT / "EXP/EXP002/children/child-019/build.py")
c20 = _load("c20_build", ROOT / "EXP/EXP002/children/child-020/build.py")
SLUG = "enveda-exp002-c022-c020-pc100"
OUT = ROOT / "EXP/EXP002/kernels/c022_c020_pc100"


def build():
    c20.build()
    nb = json.loads((c20.OUT / f"{c20.SLUG}.ipynb").read_text(encoding="utf-8"))
    kc = [c for c in nb["cells"] if c["cell_type"] == "code" and c19.K_OLD in "".join(c["source"])]
    assert len(kc) == 1 and "".join(kc[0]["source"]).count(c19.K_OLD) == 1
    kc[0]["source"] = ["".join(kc[0]["source"]).replace(c19.K_OLD, c19.K_NEW)]
    ec = [c for c in nb["cells"] if c["cell_type"] == "code" and c19.E1_OLD in "".join(c["source"])]
    assert len(ec) == 1 and "".join(ec[0]["source"]).count(c19.E1_OLD) == 1
    s = "".join(ec[0]["source"])
    assert "PubChem-lead gate" not in "".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    ec[0]["source"] = [s.replace(c19.E1_OLD, c19.E1_NEW)]
    nb["cells"][0] = {"cell_type": "markdown", "metadata": {}, "source": [__doc__]}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((c20.OUT / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb")
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", OUT)


if __name__ == "__main__":
    build()
