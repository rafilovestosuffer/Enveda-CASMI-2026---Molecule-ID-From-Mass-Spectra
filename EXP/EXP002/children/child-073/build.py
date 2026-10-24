"""child-073 / child-074 = child-064b r3 (best scored child, public 0.465) + the test-set networking insert (D-2026-10-24-14).

    .venv/Scripts/python.exe EXP/EXP002/children/child-073/build.py net     # child-073: + child-070's NET (rules)
    .venv/Scripts/python.exe EXP/EXP002/children/child-073/build.py netsw   # child-074: + child-071's NET + NETSW (rules + SWAP)

Built from the built child-064b r3 notebook (EXP/EXP002/kernels/c064b_r3); every child-064b cell byte-identical except the
markdown note. Added, verbatim from the child-070 / child-071 builders:
  (1) right after the base-list cell: child-054's r2b loader (bank _RB) + NET_CORE with child-070's 2-hour budget
      [+ child-071's NETSW block for child-074];
  (2) right after the v18 receipt cell, i.e. BEFORE child-064b's own class-3 insert cell: child-070's final cell (top
      network candidate at final rank 2 for class-3-gated molecules).
For a gated molecule the list becomes [fused #1, network candidate, child-064b's SWAP candidate (rank 3), fused #2, ...].
child-064b's base-list cell already records RAW_TOP1 (child-059 edit), so no base-list edit is made.
Output: EXP/EXP002/kernels/c073_c064b_net_r2/ or c074_c064b_netsw_r2/.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c064b_r3"


def _mod(name, rel):
    s = importlib.util.spec_from_file_location(name, ROOT / rel); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


B70 = _mod("b70s", "EXP/EXP002/children/child-070/build.py")
B71 = _mod("b71s", "EXP/EXP002/children/child-071/build.py")
L59 = B70.L59
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
C3_MARK = "# ---- child-063 (D-2026-10-22-03, = child-059's cell): class-3 insert."


def build(variant):
    assert variant in ("net", "netsw")
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    rec = [i for i in code if src(nb["cells"][i]).startswith(B70.RECEIPT_MARK)]
    c3 = [i for i in code if src(nb["cells"][i]).startswith(C3_MARK)]
    assert len(base) == 1 and len(rec) == 1 and len(c3) == 1 and base[0] < rec[0] < c3[0], (base, rec, c3)
    assert c3[0] == rec[0] + 1, "child-064b's insert cell is expected right after the receipt"
    assert "RAW_TOP1 = {}" in src(nb["cells"][base[0]]), "child-064b's base-list cell should already record RAW_TOP1"
    net = B70.BLN.LOADER + B70.NET + (B71.NETSW if variant == "netsw" else "")
    nb["cells"].insert(rec[0] + 1, mk(B70.FINAL))            # before child-064b's insert; from the back so indices stay valid
    nb["cells"].insert(base[0] + 1, mk(net))
    tag = "child-073" if variant == "net" else "child-074"
    what = "child-070's network insert (rules)" if variant == "net" else "child-071's network insert (rules + SWAP on network parents)"
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = (f"> **{tag}:** child-064b r3 + {what} at final rank 2 for class-3-gated molecules, before "
                                 "child-064b's rank-3 SWAP insert; D-2026-10-24-14.\n\n" + src(nb["cells"][md])).splitlines(keepends=True)
    old = [src(c) for c in before["cells"]]
    assert len(nb["cells"]) == len(before["cells"]) + 2
    assert sum(1 for c in nb["cells"] if src(c) in old) == len(before["cells"]) - 1   # only the markdown changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c073-c064b-net-r2" if variant == "net" else "enveda-exp002-c074-c064b-netsw-r2"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             dataset_sources=list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-training-code",
                                                                                 "rafiurrahman01/enveda-swaplib"])),
             kernel_sources=list(dict.fromkeys([k for k in (meta.get("kernel_sources") or []) if not k.startswith("rhrhrhrhrh/")]
                                               + ["rafiurrahman01/enveda-exp002-dfp-v2-r2b"])))
    out = ROOT / "EXP/EXP002/kernels" / ("c073_c064b_net_r2" if variant == "net" else "c074_c064b_netsw_r2")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells", len(nb["cells"]), "| kernel_sources", m["kernel_sources"])


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "net")
