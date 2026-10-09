"""child-002: v18 fork (parent c001, public 0.433) with the E1 lever: the timsTOF fine-tuned GLACIER on all test adducts.

    python EXP/EXP002/children/child-002/build.py [ALPHA]

One lever, two lines. GL_PKG points to rafiurrahman01/enveda-glacier-ft (fine-tuned ckpt + runner covering every test
adduct), and the v29 '[M+H]+ only' filter goes, because the fine-tune is strongest in negative mode (expA31).
ALPHA defaults to 0.6 (the parent's). Pass 0.0 to stack it on child-001 once that calibration point is known.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v18_child import build  # noqa: E402

alpha = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6
patches = [
    ("GL_PKG = os.path.dirname(find('casmi26-glacier/**/gl_runner.py'))",
     "GL_PKG = os.path.dirname(find('enveda-glacier-ft/**/gl_runner.py'))   # child-002: E1 timsTOF fine-tune"),
    ("gl_items = [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') == '[M+H]+']) for it in items]   # v29: GLACIER on [M+H]+ only (v27: +0.006)",
     "_all_sp = {it['mid']: it['spectra'] for it in ice_fuse.build_ice_input(te, {m: [] for m in cands}, covered_only=False)}\n"
     "    gl_items = [dict(it, spectra=_all_sp.get(it['mid'], it['spectra'])) for it in items]   "
     "# child-002: every test adduct (ICE input keeps only positive [M+H]+/[M+Na]+), candidates incl. ICE_UNION kept"),
]
if alpha != 0.6:
    patches.append(("ALPHA, KRR = 0.6, 3.0", f"ALPHA, KRR = {alpha!r}, 3.0   # child-002 (parent 0.6)"))
tag = f"{alpha:.1f}".replace(".", "p")
print("built", build(f"enveda-exp002-c002-glft-a{tag}", patches, ["rafiurrahman01/enveda-glacier-ft"]))
