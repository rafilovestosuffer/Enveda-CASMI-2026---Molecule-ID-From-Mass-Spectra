"""child-007: v18 fork (parent c001, public 0.433) with forward-model re-ranks off for library hits.

    python EXP/EXP002/children/child-007/build.py [both|gl] [TAU]   # TAU default 0.95 (library-hit gate)

One lever. For molecules with lib_max >= TAU (default 0.95, a confident spectral-library hit) the ICEBERG/GLACIER
re-rank of the base list (cell 16) and the GLACIER re-rank of the engine-2 fused list (cell 20) are skipped, so the
library order stands. 'gl' skips only GLACIER. Everything else, including the PubChem gate, is unchanged.

Evidence (lib class, val_fold0np_lib, 241 molecules; the only harness class whose sign matched public twice):
fusion_core ICE_LAM_LIB = GL_LAM_LIB = 0 on the v18 config +0.039 [+0.020, +0.061]; GL only +0.030; nospec -0.013,
dbdrop 0.000 (reports/val/v18h_*.txt). Exact v18 config (POST_ICE 0): gate 0.9 +0.036 / nospec -0.008;
gate 0.95 +0.034 [+0.018, +0.052] / nospec -0.001 / dbdrop 0 (reports/val/v18x_*.txt, expA41).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v18_child import build  # noqa: E402

mode = sys.argv[1] if len(sys.argv) > 1 else "both"
assert mode in ("both", "gl"), mode
tau = float(sys.argv[2]) if len(sys.argv) > 2 else 0.95
T = f"{tau!r}"
A_OLD = """    if BASE_ICE and ice and any(v is not None for v in ice.values()):
        try:
            order = ice_fuse.rerank(smis, keys, scs, forms, ice, lam=ICE_LAM, top_n=TOPN)
            order = gl_rerank(order, smis, keys, scs, forms, ice, gl, TOPN)"""
if mode == "both":
    A_NEW = A_OLD.replace("    if BASE_ICE and ice and any(",
                          "    _c7_lib = lib_max >= " + T + "   # child-007: library hit -> keep the library order\n"
                          "    C7_SKIPPED += int(_c7_lib)\n"
                          "    if BASE_ICE and ice and not _c7_lib and any(")
else:
    A_NEW = A_OLD.replace("            order = gl_rerank(order, smis, keys, scs, forms, ice, gl, TOPN)",
                          "            _c7_lib = lib_max >= " + T + "   # child-007: library hit -> no GLACIER term\n"
                          "            C7_SKIPPED += int(_c7_lib)\n"
                          "            order = order if _c7_lib else gl_rerank(order, smis, keys, scs, forms, ice, gl, TOPN)")
C_OLD = "                    _g = gl_of(mid)\n"
C_NEW = ("                    _g = gl_of(mid) if _C7_LIB.get(str(mid), 0.0) < " + T + " else {}   "
         "# child-007: no GLACIER on library hits\n")
patches = [
    ("for m in list(BASE):\n    smis, keys, lib_max, scs, forms = BASE[m]\n",
     "C7_SKIPPED = 0\n_C7_LIB = {str(m): v[2] for m, v in BASE.items()}   # child-007: lib_max before BASE is trimmed\n"
     "for m in list(BASE):\n    smis, keys, lib_max, scs, forms = BASE[m]\n"),
    (A_OLD, A_NEW),
    (C_OLD, C_NEW),
    ("    fs = pd.DataFrame(out, columns=['molecule_id', 'smiles'])\n",
     "    fs = pd.DataFrame(out, columns=['molecule_id', 'smiles'])\n"
     f"    print('child-007 ({mode}) library hits without forward re-rank', C7_SKIPPED, 'of', len(_C7_LIB))\n"),
]
print("built", build(f"enveda-exp002-c007-libfwd-{mode}-t{T.replace('.', 'p')}", patches))
