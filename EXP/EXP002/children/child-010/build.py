"""child-010: child-009 (nursrijan 0.435 overlay + samanyu fuse 80 + ICE-only) + child-007's library-hit gate:
no ICEBERG/GLACIER re-rank for molecules with lib_max >= 0.95, in the base re-rank, the fused-list re-rank (GLACIER
and the ICE-only fallback) and both overlay re-ranks. Build after child-009 (reads its built notebook).

    python EXP/EXP002/children/child-010/build.py [TAU]
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c009_mfcb_fuse80_iceonly/enveda-exp002-c009-mfcb-fuse80-iceonly.ipynb"
TAU = sys.argv[1] if len(sys.argv) > 1 else "0.95"
SLUG = f"enveda-exp002-c010-c009-libgate-t{TAU.replace('.', 'p')}"
LIB = f"_C7_LIB.get(str({{}}), 0.0) >= {TAU}"
A_OLD = "    if BASE_ICE and ice and any(v is not None for v in ice.values()):\n"
PATCHES = [
    ("for m in list(BASE):\n    smis, keys, lib_max, scs, forms = BASE[m]\n",
     "C7_SKIPPED = 0\n_C7_LIB = {str(m): v[2] for m, v in BASE.items()}   # child-010: lib_max before BASE is trimmed\n"
     "for m in list(BASE):\n    smis, keys, lib_max, scs, forms = BASE[m]\n", 1),
    (A_OLD, f"    _c7_lib = lib_max >= {TAU}   # child-010: library hit -> keep the library order\n"
            "    C7_SKIPPED += int(_c7_lib)\n"
            "    if BASE_ICE and ice and not _c7_lib and any(v is not None for v in ice.values()):\n", 1),
    ("                    _g = gl_of(mid)\n",
     f"                    _g = {{}} if {LIB.format('mid')} else gl_of(mid)   # child-010\n", 1),
    ("(ice if (CELL19_ICE or not gl_of(mid)) else {})",
     f"(ice if ((CELL19_ICE or not gl_of(mid)) and not {LIB.format('mid')}) else {{}})", 1),
    ("        _gl = gl_of(_mid)\n", f"        _gl = {{}} if {LIB.format('_mid')} else gl_of(_mid)   # child-010\n", 2),
    ("        _ice = ICE_SCORES.get(_mid, {}) if isinstance(ICE_SCORES, dict) else {}\n",
     f"        _ice = {{}} if {LIB.format('_mid')} else (ICE_SCORES.get(_mid, {{}}) if isinstance(ICE_SCORES, dict) else {{}})"
     "   # child-010\n", 2),
    ("    fs = pd.DataFrame(out, columns=['molecule_id', 'smiles'])\n",
     "    fs = pd.DataFrame(out, columns=['molecule_id', 'smiles'])\n"
     "    print('child-010 library hits without forward re-rank', C7_SKIPPED, 'of', len(_C7_LIB))\n", 1),
]


def main():
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    for old, new, n in PATCHES:
        hits = sum("".join(c["source"]).count(old) for c in nb["cells"] if c["cell_type"] == "code")
        assert hits == n, (old[:70], hits, n)
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                c["source"] = ["".join(c["source"]).replace(old, new)]
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": [__doc__]})
    out = ROOT / f"EXP/EXP002/kernels/c010_c009_libgate_t{TAU.replace('.', 'p')}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", out)


if __name__ == "__main__":
    main()
