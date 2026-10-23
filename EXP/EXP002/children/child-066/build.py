"""child-066 = child-060a (gluzdov v18 fork) + engine-1 generator config D + SWAP products ranked by engine 1
(the lean-DSWAP probe's mechanism inside the full pipeline), SWAP pre-selection by our r2b instead of D2. D-2026-10-22-09.

Real-test evidence (22 Oct): lean-DSWAP (engine 1's generated candidates under D + SWAP, ranked by engine 1) = public
0.042 = 5.3 molecule-equivalents vs config D alone 0.018 (2.3) and production A 0.011 (1.4).

Changes vs child-060a (asserted):
  (1) engine cell: GEN_N_ANALOG 20 -> config D (gen_n_analog 30, gen_min_sim 0.15, gen_max_per_parent 60,
      gen_max_total 600; expA84 / gen_patch.py D), the same generator the DSWAP probe used;
  (2) a SWAP cell right after the engine cell (patches/swap_patch.py SWAP_CELL, NOT tiered: products go through
      Engine.generate's per-product path and engine 1 ranks them), time budget 5,400 s; its six D2 loading lines are
      replaced by child-054's DreamsFP-v2 loader with r2b s18000 (expA143 / expA147: r2b ranks class-3 candidates better
      than D2), the SWAP library from rafiurrahman01/enveda-swaplib.
Rafi account. Output: EXP/EXP002/kernels/c066_c060a_dswap_r2b/.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c060b_gluzdov_v18"   # 22 Oct: base = c060b (= gluzdov v19, 0.464)
# 23 Oct (D-2026-10-23-05): argv[1] = "c062b" builds child-067 = the same SWAP cell on child-062b (r2b PubChem ordering)
BASE = sys.argv[1] if len(sys.argv) > 1 else "c060b"
assert BASE in ("c060b", "c062b")
if BASE == "c062b":
    SRC_DIR = ROOT / "EXP/EXP002/kernels/c062b_r2b"
CKPT, KSRC = "dfp_v2_r2b_s18000.pt", "rafiurrahman01/enveda-exp002-dfp-v2-r2b"
_a = importlib.util.spec_from_file_location("swp66", ROOT / "EXP/EXP002/patches/swap_patch.py")
SWP = importlib.util.module_from_spec(_a); _a.loader.exec_module(SWP)
GEN_OLD = "GEN_N_ANALOG = 20\nE.cfg.gen_n_analog = GEN_N_ANALOG\n"
GEN_NEW = ("# child-066: engine-1 generator config D (expA84; gen_patch.py 'D'), as in the lean-DSWAP probe\n"
           "GEN_N_ANALOG = 30\nE.cfg.gen_n_analog = GEN_N_ANALOG\n"
           "E.cfg.gen_min_sim, E.cfg.gen_max_per_parent, E.cfg.gen_max_total = 0.15, 60, 600\n")
D2_LINES = ("_swd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))\n"
            "assert _swd2, 'dreamsfp_d2.pt not attached'\n"
            "sys.path.insert(0, os.path.dirname(_swd2[0]))\n"
            "import dreams_model as _swdm\n"
            "_swdm.patch_fpnet_load_model()\n"
            "_SWB = fpnet.ModelBank([_swd2[0]], device=dev)\n")
_t = ast.parse((ROOT / "EXP/EXP002/children/child-054/build.py").read_text(encoding="utf-8"))
NEW_BANK54 = [ast.literal_eval(n.value) for n in _t.body if isinstance(n, ast.Assign)
              and any(getattr(t, "id", None) == "NEW_BANK" for t in n.targets)][0]
LOADER = textwrap.dedent(NEW_BANK54.split("    bank = fpnet.ModelBank(models, device=dev)\n", 1)[1].replace("{ckpt}", CKPT))
LOADER = (LOADER.replace("bank_O = fpnet.ModelBank([_dfp[0]], device=dev)", "_SWB = fpnet.ModelBank([_dfp[0]], device=dev)")
          .replace("print('child-054 DreamsFP-v2:', _dfp[0], type(bank_O.models[0]).__name__, flush=True)",
                   "print('child-066 SWAP ranker r2b:', _dfp[0], type(_SWB.models[0]).__name__, flush=True)")
          .replace("n_zE = 0\n", ""))
assert "_SWB = fpnet.ModelBank([_dfp[0]]" in LOADER and "bank_O" not in LOADER
assert SWP.SWAP_CELL.count(D2_LINES) == 1
# 22 Oct (D-2026-10-22-10): the rule generator keeps its 6-parent default (v17: 20 parents -0.008 public; child-042 D
# -0.007); SWAP uses its own 30 spectral parents (sim >= 0.15, as child-059) and engine 1 ranks its products.
SWAP = "SW_N_PARENTS, SW_MIN_SIM, SW_BUDGET_S = 30, 0.15, 5400\n" + SWP.SWAP_CELL.replace(D2_LINES, LOADER)
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    eng = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and "GEN_N_ANALOG = 6\n" in src(c) and "V1FE(" in src(c)]
    assert len(eng) == 1, eng
    nb["cells"].insert(eng[0] + 1, mk(SWAP))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    head = ("> **child-066:** child-060b + SWAP products (30 spectral parents) ranked by engine 1 "
            "(SWAP pre-selection by our DreamsFP-v2 r2b; D-2026-10-22-09/10).\n\n")
    if BASE == "c062b":
        head = ("> **child-067:** child-062b (child-060b + r2b PubChem ordering) + child-066's SWAP products (30 spectral "
                "parents) ranked by engine 1 (SWAP pre-selection by r2b); D-2026-10-23-05.\n\n")
    nb["cells"][md]["source"] = (head + src(nb["cells"][md])).splitlines(keepends=True)
    assert len(nb["cells"]) == len(before["cells"]) + 1
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    old = [src(c) for c in before["cells"]]
    assert sum(1 for c in nb["cells"] if src(c) in old) == len(before["cells"]) - 1   # first markdown changed
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c066-c060b-swap-r2b" if BASE == "c060b" else "enveda-exp002-c067-c062b-swap-r2b"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             dataset_sources=list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-training-code",
                                                                                "rafiurrahman01/enveda-swaplib"])),
             kernel_sources=list(dict.fromkeys(list(meta.get("kernel_sources") or []) + [KSRC])))
    out = ROOT / ("EXP/EXP002/kernels/c066_c060b_swap_r2b" if BASE == "c060b" else "EXP/EXP002/kernels/c067_c062b_swap_r2b")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug)


if __name__ == "__main__":
    build()
