"""child-047 = <base> + the public v51 engine-2 ranker recipe: max_depth 6 -> 7 in both engine-2 rankers and larger seed
bags (casmi_engine SEEDS (0, 1) -> (0..5); pv SEEDS (0..3) -> (0..7)). Four literals inside the ENG_FILES cell, nothing else.

    .venv/Scripts/python.exe EXP/EXP002/children/child-047/build.py            # base child-027 (default)
    .venv/Scripts/python.exe EXP/EXP002/children/child-047/build.py c040       # base child-040 (or c042)

Source of the recipe: dmitriigluzdov/casmi-26-from-spectra-to-structures (pulled 17 Oct; its version 51, public 0.450 vs
0.446 for its version 49), credited there to ghazarosbarseghyan91 / evgendvorkin v14. The diff of the ENG_FILES dicts
(tmp/public_nb_1018, ast.literal_eval only) is exactly these four literals plus a ChEBI path that does not apply to us.
eng_runner still sets E.RANK.SEEDS = (0, 1) at run time in both notebooks, so casmi_engine's bag is overridden there as
in the public version; we keep the text byte-identical to the public recipe rather than "fixing" it.
Engine-2 levers cannot be judged on our panels (D-2026-10-15-01); the reading is public only (DECISION_LOG D-2026-10-18-03).
Outputs: EXP/EXP002/kernels/c047_<base>_e2deep/ (Rafi id), tmp/c047_<base>_e2deep_rhrh/.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASES = {"c027": "c027_c026_fraggap", "c040": "c040_c027_arbnoc_genr2", "c042": "c042_c040_gend",
         "c028": "c028_c027_e1gap_lock"}   # c028 added 18 Oct for the child-053 stack (D-2026-10-18-12)
EDITS = [
    (r"averaged\n    SEEDS = (0, 1)\n    GBM = dict(max_depth=6,",
     r"averaged\n    SEEDS = (0, 1, 2, 3, 4, 5)  # 6-seed bag (ghazarosbarseghyan91 v14 seeds)\n    GBM = dict(max_depth=7,"),
    (r"W1_PRIORS = (0.30, 0.60)\n    SEEDS = (0, 1, 2, 3)\n    GBM = dict(max_depth=6,",
     r"W1_PRIORS = (0.30, 0.60)\n    SEEDS = (0, 1, 2, 3, 4, 5, 6, 7)  # 8-seed bag (ghazarosbarseghyan91 v14 seeds)\n    GBM = dict(max_depth=7,"),
]


def eng_files(nb):
    out = {}
    for c in nb["cells"]:
        s = "".join(c["source"])
        if c["cell_type"] != "code" or "ENG_FILES" not in s:
            continue
        tree = ast.parse("\n".join(l for l in s.splitlines() if not l.lstrip().startswith(("!", "%"))))
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "ENG_FILES" for t in node.targets):
                out.update(ast.literal_eval(node.value))
    return out


def build(base="c027", out_root=ROOT):
    folder = ROOT / "EXP/EXP002/kernels" / BASES[base]
    src_nb = next(folder.glob("*.ipynb"))
    before = json.loads(src_nb.read_text(encoding="utf-8"))
    nb = json.loads(src_nb.read_text(encoding="utf-8"))
    src = lambda c: "".join(c["source"])
    hit = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and "ENG_FILES" in src(c)]
    assert len(hit) == 1, hit
    s = src(nb["cells"][hit[0]])
    for old, new in EDITS:
        assert s.count(old) == 1, (base, old[:40], s.count(old))
        s = s.replace(old, new)
    nb["cells"][hit[0]]["source"] = s.splitlines(keepends=True)
    nb["cells"][0]["source"] = ("child-047: " + base + " + the public v51 engine-2 ranker recipe (max_depth 7, seed bags 6 / 8; "
                                "dmitriigluzdov v51, credited to ghazarosbarseghyan91 / evgendvorkin v14). Everything else is "
                                + base + ".\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) and changed == sorted({0, hit[0]}), changed
    fa, fb = eng_files(before), eng_files(nb)
    assert set(fa) == set(fb) and sorted(k for k in fa if fa[k] != fb[k]) == ["casmi_engine.py", "pv.py"]
    for name in ("casmi_engine.py", "pv.py"):
        ast.parse(fb[name])                 # the patched engine files still parse
        assert "max_depth=6" not in fb[name] and fb[name].count("max_depth=7") == 1
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c047-{base}-e2deep"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / f"EXP/EXP002/kernels/c047_{base}_e2deep"),
                     ("rhrhrhrhrh", out_root / f"tmp/c047_{base}_e2deep_rhrh")):
        ds = list(meta["dataset_sources"])
        if owner == "rhrhrhrhrh":
            ds = [x.replace("rafiurrahman01/enveda-glacier-ft", "rhrhrhrhrh/enveda-glacier-ft") for x in ds]
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", dataset_sources=ds)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    b = sys.argv[1] if len(sys.argv) > 1 else "c027"
    outs, changed = build(b)
    print("child-047 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed cells", changed)
