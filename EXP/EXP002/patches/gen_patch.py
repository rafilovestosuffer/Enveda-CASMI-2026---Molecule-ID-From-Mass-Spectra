"""Engine-1 generator configs for production-lineage notebooks (NPX validation kernels and submission children).

Configs (values identical to the expA84 / expA86 / expA89 CPU kernels in build_genrecall_kernel.py):
  B : gen_n_analog 12, gen_min_sim 0.25, gen_max_total 300
  C : B + gen_max_per_parent 120, gen_max_total 450
  D : gen_n_analog 30, gen_min_sim 0.15, gen_max_per_parent 60, gen_max_total 600
  F : B + 6 fingerprint parents (<= 150 extra products)      (FPGEN_PATCH of build_genrecall_kernel.py)
  G : B + 12 fingerprint parents (<= 300 extra products)
  H : D + 6 fingerprint parents (<= 150 extra products)
apply(nb, cfg) changes ONLY the engine-1 EngineCfg line; for F/G it also inserts one code cell right after the v1 engine
cell (after hooks_v1 is installed by V1FE, before the base-list cell) that wraps Engine.run / Engine.generate exactly as
in the CPU kernels and sets FP_K / FP_MAX. Everything else in the notebook is untouched.
"""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _assignments(path, names):
    """Values of top-level assignments in build_genrecall_kernel.py, read statically (no import: that module loads
    build_npx_kernel.py, which loads this one). Only string constants and lists of (str, dict(...)) are expected."""
    out = {}
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", None) in names:
            out[node.targets[0].id] = eval(compile(ast.Expression(node.value), str(path), "eval"),
                                           {"__builtins__": {}, "dict": dict})
    missing = set(names) - set(out)
    if missing:
        raise KeyError(sorted(missing))
    return out


_BG = type("BG", (), _assignments(ROOT / "EXP/EXP002/patches/build_genrecall_kernel.py",
                                  ("FPGEN_PATCH", "CONFIGS", "CONFIGS_PARENTS", "CONFIGS_FPGEN", "CONFIGS_FPGEN_D")))

ANCHOR = "E = Engine(L, P, tfp, EngineCfg(generate=True), bank)"
_B = dict(gen_n_analog=12, gen_min_sim=0.25, gen_max_total=300)
CONFIGS = {"B": dict(_B), "C": dict(gen_n_analog=12, gen_min_sim=0.25, gen_max_per_parent=120, gen_max_total=450),
           "D": dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600),
           "F": dict(_B, fp_k=6, fp_max_total=150), "G": dict(_B, fp_k=12, fp_max_total=300)}
CONFIGS["H"] = dict(CONFIGS["D"], fp_k=6, fp_max_total=150)        # expA95: D + 6 fingerprint parents
FP_PATCH = _BG.FPGEN_PATCH
# the CPU kernels' configs must be the same numbers
assert dict(_BG.CONFIGS)["B_parents12"] == CONFIGS["B"] and dict(_BG.CONFIGS)["C_parents12_cap"] == CONFIGS["C"]
assert dict(_BG.CONFIGS_PARENTS)["D_parents30"] == CONFIGS["D"]
assert dict(_BG.CONFIGS_FPGEN)["F_B_fp6"] == CONFIGS["F"] and dict(_BG.CONFIGS_FPGEN)["G_B_fp12"] == CONFIGS["G"]
assert dict(_BG.CONFIGS_FPGEN_D)["H_D_fp6"] == CONFIGS["H"] and dict(_BG.CONFIGS_FPGEN_D)["D_parents30"] == CONFIGS["D"]


def engine_kwargs(cfg):
    return {k: v for k, v in CONFIGS[cfg].items() if not k.startswith("fp_")}


def apply(nb, cfg):
    """Patch a notebook dict in place for generator config cfg; returns the number of inserted cells (0 or 1)."""
    if cfg not in CONFIGS:
        raise ValueError(cfg)
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    hits = [c for c in code if ANCHOR in "".join(c["source"])]
    if len(hits) != 1 or "".join(hits[0]["source"]).count(ANCHOR) != 1:
        raise ValueError("engine anchor must occur exactly once")
    kw = ", ".join(f"{k}={v!r}" for k, v in engine_kwargs(cfg).items())
    src = "".join(hits[0]["source"]).replace(ANCHOR, f"E = Engine(L, P, tfp, EngineCfg(generate=True, {kw}), bank)"
                                                     f"   # generator config {cfg} (expA84/86/89)")
    hits[0]["source"] = [src]
    c = CONFIGS[cfg]
    if "fp_k" not in c:
        return 0
    i = nb["cells"].index(hits[0])
    cell = FP_PATCH + f"FP_K, FP_MAX = {c['fp_k']}, {c['fp_max_total']}\nprint('generator config {cfg}: fingerprint parents', FP_K, 'max extra', FP_MAX, flush=True)\n"
    nb["cells"].insert(i + 1, dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=[cell]))
    return 1
