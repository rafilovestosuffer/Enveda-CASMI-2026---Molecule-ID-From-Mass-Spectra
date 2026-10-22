"""child-063 = child-060<base> (gluzdov v18 fork) + child-059's class-3 insert (SWAP products ranked by DreamsFP D2,
inserted at final rank 2 or 3 for molecules gated as class 3: engine 1's raw top-1 ranker score < 1.5 AND library
match < 0.8). D-2026-10-22-03. Team-account (rhrhrhrhrh) kernel only (SWAP reads the rhrh kernel output
enveda-exp002-swaplib).

    .venv/Scripts/python.exe EXP/EXP002/children/child-063/build.py <a|b> <2|3>

Cells are child-059's, taken verbatim from its builder (SWAP_CELL of patches/swap_patch.py, the RAW_TOP1 edit of the
base-list cell, the D2-bank release cell and the FINAL insert cell); the FINAL cell goes right after v18's final
receipt cell (V43_DATASET_SOURCES), before the figure cells, so the receipt validates the v18 list and the insert acts
last. Outputs: tmp/c063<base>_r<rank>_rhrh/.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = sys.argv[1] if len(sys.argv) > 1 else "a"
RANK = int(sys.argv[2]) if len(sys.argv) > 2 else 2
assert BASE in ("a", "b", "62a", "62b") and RANK in (2, 3)
BLABEL = BASE if BASE.startswith("62") else "60" + BASE
SRC_DIR = ROOT / (f"EXP/EXP002/kernels/c0{BASE}_r2b" if BASE.startswith("62") else f"EXP/EXP002/kernels/c060{BASE}_gluzdov_v18")
_t = ast.parse((ROOT / "EXP/EXP002/children/child-059/build.py").read_text(encoding="utf-8"))
L59 = {t.id: ast.literal_eval(n.value) for n in _t.body if isinstance(n, ast.Assign) for t in n.targets
       if getattr(t, "id", None) in ("FINAL", "FREE", "BASE_MARK", "BASE_INIT", "POOLPOP")}
_a = importlib.util.spec_from_file_location("swp63", ROOT / "EXP/EXP002/patches/swap_patch.py")
SWP = importlib.util.module_from_spec(_a); _a.loader.exec_module(SWP)
ENGINE_MARK = "L, E = _external_reference_engine("
RECEIPT_MARK = "V43_DATASET_SOURCES = "
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    eng = [i for i in code if ENGINE_MARK in src(nb["cells"][i]) and "V1FE(" in src(nb["cells"][i])]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    rec = [i for i in code if src(nb["cells"][i]).startswith(RECEIPT_MARK)]
    assert len(eng) == 1 and len(base) == 1 and len(rec) == 1 and eng[0] < base[0] < rec[0], (eng, base, rec)
    bs = src(nb["cells"][base[0]])
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-063: engine 1's raw top-1 ranker score (class-3 gate)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-063\n" + L59["POOLPOP"])
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    final = (L59["FINAL"].replace("__C3_RANK__", str(RANK)).replace("__USE_SWAP__", "True").replace("__USE_ISO__", "False")
             .replace("child-059 (D-2026-10-20-15): class-3 insert. Final cell, after E2R2.",
                      "child-063 (D-2026-10-22-03, = child-059's cell): class-3 insert. After the v18 receipt."))
    # insert from the back so the earlier indices stay valid
    nb["cells"].insert(rec[0] + 1, mk(final))
    nb["cells"].insert(base[0] + 1, mk(L59["FREE"]))
    nb["cells"].insert(eng[0] + 1, mk("SW_TIERED = True\nSW_N_PARENTS, SW_MIN_SIM, SW_BUDGET_S = 30, 0.15, 5400\n" + SWP.SWAP_CELL))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = (f"> **child-063:** child-0{BLABEL} + child-059's class-3 insert (best SWAP product by DreamsFP D2 "
                                 f"at final rank {RANK} for molecules gated as class 3; D-2026-10-22-03).\n\n"
                                 + src(nb["cells"][md])).splitlines(keepends=True)
    assert len(nb["cells"]) == len(before["cells"]) + 3
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    old = [src(c) for c in before["cells"]]
    kept = sum(1 for c in nb["cells"] if src(c) in old)
    assert kept == len(before["cells"]) - 2, (kept, len(before["cells"]))   # first markdown + base-list cell changed
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c063{BASE}-c3sr{RANK}"
    m = dict(meta, id=f"rhrhrhrhrh/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             dataset_sources=list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-dreamsfp-d2"])),
             kernel_sources=list(dict.fromkeys(list(meta.get("kernel_sources") or []) + ["rhrhrhrhrh/enveda-exp002-swaplib"])))
    out = ROOT / "tmp" / f"c063{BASE}_r{RANK}_rhrh"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells +3")


if __name__ == "__main__":
    build()
