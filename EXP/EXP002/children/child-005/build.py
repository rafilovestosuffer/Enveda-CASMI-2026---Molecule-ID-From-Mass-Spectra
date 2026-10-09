"""child-005: v18 fork (parent 0.433) + ONE lever: a natural-product catalogue bonus in v18's pool popularity re-rank.

    python EXP/EXP002/children/child-005/build.py [NP_BONUS]

v18 re-ranks the top-60 base list by z(ranker) + 0.15 * pop. This adds NP_BONUS * [candidate is in LOTUS or NPAtlas]
(pool_np bits 2|4, from dmitriigluzdov/casmi26-pubchem-popularity-prior, already attached to v18). Evidence: fold-safe
FPNet held-out study (expA20): on LOTUS/NPAtlas answers the bit raises MRR 0.467 -> 0.540, on non-catalogue answers
0.815 -> 0.812 (no harm); fold0_np replay on top of global pop: +0.015 (CI -0.022 to +0.019). The hidden test comes
from biological extracts. If pool_np cannot be loaded the bonus is 0 (v18 behaviour).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from v18_child import build  # noqa: E402

bonus = float(sys.argv[1]) if len(sys.argv) > 1 else 0.5
load_old = "assert len(POOL_POP) == len(P.key), (len(POOL_POP), len(P.key))"
load_new = (load_old + "\n"
            f"NP_BONUS = {bonus!r}   # child-005: LOTUS/NPAtlas catalogue bonus\n"
            "try:\n"
            "    POOL_NP = np.load(find('pool_np.npy'))\n"
            "    assert len(POOL_NP) == len(P.key), (len(POOL_NP), len(P.key))\n"
            "    print('child-005 NP bonus', NP_BONUS, '| catalogue rows', int(((POOL_NP & 6) > 0).sum()))\n"
            "except Exception as _c5_e:\n"
            "    POOL_NP, NP_BONUS = None, 0.0\n"
            "    print('child-005 pool_np unavailable -> NP bonus off:', repr(_c5_e))")
f_old = "f_ = z_ + POOLPOP_MU * np.where(isg_, 0.0, POOL_POP[np.maximum(pid_, 0)])"
f_new = (f_old + "\n"
         "            if POOL_NP is not None and NP_BONUS:   # child-005\n"
         "                f_ = f_ + NP_BONUS * np.where(isg_, 0.0, ((POOL_NP[np.maximum(pid_, 0)] & 6) > 0).astype(np.float64))")
tag = f"{bonus:.2f}".replace(".", "p")
print("built", build(f"enveda-exp002-c005-npbonus{tag}", [(load_old, load_new), (f_old, f_new)]))
