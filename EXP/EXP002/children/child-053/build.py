"""child-053 = <base> + PubChemLite CC0 structures in engine 2's candidate pool: the 17-line block of
ahmedberatozer/casmi26-v14-pubchemlite (from Hongbin Gu, guhongbin/casmi26-v447-pubchemlite) inserted into casmi_engine.py
right after the ChEBI / LIPID MAPS block, plus the dataset franciscoangulo/casmi26-pubchemlite-cc0-candidate-fingerprints
(CC0-1.0; 385,760 fingerprinted PubChemLite structures absent from COCONUT). Nothing else changes.

    .venv/Scripts/python.exe EXP/EXP002/children/child-053/build.py            # base child-027 (default)
    .venv/Scripts/python.exe EXP/EXP002/children/child-053/build.py c047       # base child-047 (c027 + v51 e2deep recipe)
    .venv/Scripts/python.exe EXP/EXP002/children/child-053/build.py c028       # base child-028 e1gap_lock (built, push only after the 19 Oct reading)

The block is copied from the pulled v14 notebook cell (tmp/public_nb_1018b, sha256 pinned below), so the patched engine
file is byte-identical to v14's on the c027 base (child-027's engine files equal ahmedberatozer v13's; v14 = v13 + this
block). Public evidence for the block on three lineages (18 Oct): ahmedberatozer v13 0.451 -> v14 team 0.455; E006 rel150
0.446 -> guhongbin v459 0.454; guhongbin's own lineage 0.436 -> 0.442 (author's code comment). Engine-2 levers cannot be
judged on our panels (D-2026-10-15-01); the reading is public only.
Outputs: EXP/EXP002/kernels/c053_<base>_pcl/ (Rafi id), tmp/c053_<base>_pcl_rhrh/.
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASES = {"c027": "c027_c026_fraggap", "c047": "c047_c027_e2deep", "c028": "c028_c027_e1gap_lock",
         "c047c028": "c047_c028_e2deep",   # c047c028 = c028 e1gap_lock + the v51 e2deep recipe (child-047 build.py c028)
         "c050": "c050_seyit_n1a"}         # verbatim seyitkaangunes E006 + N1A + CC BY (public 0.452); engine = c027's
V14 = ROOT / "tmp/public_nb_1018b/ahmedberatozer_casmi26-v14-pubchemlite"
SEG_SHA = "6c34a256e5c0f2a441ee9dce01a736313298049a9281c7f2a775e337b0b62d85"
DATASET = "franciscoangulo/casmi26-pubchemlite-cc0-candidate-fingerprints"
BS = chr(92)
ANCHOR = 'log(f"+ ChEBI/LIPID MAPS {int(bnew.sum()):,} new structures")' + BS + "n"
NEXT = "    tr = pd.DataFrame"


def eng_cell(nb):
    hit = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and "ENG_FILES" in "".join(c["source"])]
    assert len(hit) == 1, hit
    return hit[0]


def eng_files(nb):
    s = "".join(nb["cells"][eng_cell(nb)]["source"])
    tree = ast.parse("\n".join(l for l in s.splitlines() if not l.lstrip().startswith(("!", "%"))))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "ENG_FILES" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("no ENG_FILES literal")


def v14_segment():
    nb = json.loads(next(V14.glob("*.ipynb")).read_text(encoding="utf-8"))
    s = "".join(nb["cells"][eng_cell(nb)]["source"])
    assert s.count(ANCHOR) == 1
    i = s.index(ANCHOR) + len(ANCHOR)
    seg = s[i:s.index(NEXT, i)]
    assert hashlib.sha256(seg.encode("utf-8")).hexdigest() == SEG_SHA, "v14 block changed"
    return seg, eng_files(nb)["casmi_engine.py"]


def build(base="c027", out_root=ROOT):
    seg, v14_engine = v14_segment()
    folder = ROOT / "EXP/EXP002/kernels" / BASES[base]
    src_nb = next(folder.glob("*.ipynb"))
    before = json.loads(src_nb.read_text(encoding="utf-8"))
    nb = json.loads(src_nb.read_text(encoding="utf-8"))
    k = eng_cell(nb)
    s = "".join(nb["cells"][k]["source"])
    assert s.count(ANCHOR) == 1 and "pubchemlite" not in s.lower()
    i = s.index(ANCHOR) + len(ANCHOR)
    assert s[i:].startswith(NEXT)
    nb["cells"][k]["source"] = (s[:i] + seg + s[i:]).splitlines(keepends=True)
    nb["cells"][0]["source"] = ("child-053: " + base + " + PubChemLite CC0 structures in engine 2's candidate pool (the v14 "
                                "block of ahmedberatozer/casmi26-v14-pubchemlite, from Hongbin Gu / guhongbin v447; dataset "
                                "franciscoangulo/casmi26-pubchemlite-cc0-candidate-fingerprints, CC0-1.0). Everything else is "
                                + base + ".\n\n" + "".join(nb["cells"][0]["source"])).splitlines(keepends=True)
    changed = [j for j, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) and changed == sorted({0, k}), changed
    fa, fb = eng_files(before), eng_files(nb)
    assert set(fa) == set(fb) and [n for n in fa if fa[n] != fb[n]] == ["casmi_engine.py"]
    ast.parse(fb["casmi_engine.py"])
    blk_start = v14_engine.index("    # v14 (from Hongbin Gu")
    blk = v14_engine[blk_start:v14_engine.index(NEXT, blk_start)]
    assert fb["casmi_engine.py"].replace(blk, "", 1) == fa["casmi_engine.py"]   # only the block was added
    if base == "c027":
        assert fb["casmi_engine.py"] == v14_engine                               # byte-identical to v14's engine
    for c in nb["cells"]:
        if c["cell_type"] == "code":     # some public notebooks store a cell's source as one string, not a list of lines
            text = c["source"] if isinstance(c["source"], str) else "".join(c["source"])
            compile("\n".join(l for l in text.splitlines() if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c053-{base}-pcl"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / f"EXP/EXP002/kernels/c053_{base}_pcl"),
                     ("rhrhrhrhrh", out_root / f"tmp/c053_{base}_pcl_rhrh")):
        ds = [x for x in meta["dataset_sources"] if x != DATASET] + [DATASET]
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
    print("child-053 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed cells", changed)
