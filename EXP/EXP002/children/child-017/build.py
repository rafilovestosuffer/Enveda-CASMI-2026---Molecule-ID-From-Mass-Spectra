"""child-017: child-016 + GLACIER-E1 (timsTOF fine-tune) as a third forward term in the PubChem reorder only.

E1 runs separately from production GLACIER (which stays pretrained, [M+H]+ only, on every main list) on every test
adduct, negative mode included, for the same candidates ICE/GLACIER score (incl. the PubChem lists of molecules the
gate may use). The child-015 cross-formula reorder becomes z(pc_fz) + 1 z(ICE) + 1 z(GL) + 1 z(E1). Weight 1 was set
before looking (the post-hoc best was 2). Main lists, gate inputs and the child-016 gate are unchanged.

Leak-free evidence (HOLD-180, 1,200 molecules no model saw, real PubChem candidates; fwd_hold v1, 13 Oct):
  PubChem-list MRR, base f.z 0.408: ICE+GL cross (child-015) 0.549; ICE+GL+E1 cross 0.579 (+0.030 over child-015;
  vs base +0.171 [+0.154, +0.188]). Negative-mode molecules: E1 +0.155, production 0.
  Clean E1 decoy eval (HOLD-180 truths and decoys), 2 seeds: all-adduct MRR 0.789 -> 0.919 and 0.773 -> 0.919.

    python EXP/EXP002/children/child-017/build.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


def _load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


sys.modules["build"] = _load("c15_build", ROOT / "EXP/EXP002/children/child-015/build.py")   # child-016 imports it as `build`
c16 = _load("c16_build", ROOT / "EXP/EXP002/children/child-016/build.py")

SLUG = "enveda-exp002-c017-c016-e1pc"
OUT = ROOT / "EXP/EXP002/kernels/c017_c016_e1pc"
E1_DATASET = "rafiurrahman01/enveda-glacier-ft"
MARK = "# ---- child-015: cross-formula PubChem reorder"
OLD_TERM = "+ C15_W_GL * _c15_z([_c15_val(_gl, x) for x in _lst]))"
NEW_TERM = ("+ C15_W_GL * _c15_z([_c15_val(_gl, x) for x in _lst])\n"
            "                  + C17_W_E1 * _c15_z([_c15_val(E1_SCORES.get(str(_m), {}), x) for x in _lst]))")

E1_BLOCK = r'''# ---- child-017: GLACIER-E1 (timsTOF fine-tune) on every adduct, for the PubChem reorder only
C17_W_E1, E1_SCORES = 1.0, {}
try:
    E1_PKG = os.path.dirname(find('enveda-glacier-ft/**/gl_runner.py'))
    _e1_items = ice_fuse.build_ice_input(te, cands, covered_only=False)   # all adducts, negative mode included
    print('child-017 E1 input molecules', len(_e1_items), 'candidates', sum(len(it['cands']) for it in _e1_items), flush=True)
    gc.collect(); torch.cuda.empty_cache()
    E1_SCORES = gl_fuse.run_gl(E1_PKG, _e1_items, workdir='/kaggle/working/e1_work', device='cuda', budget_s=1800,
                               site='/kaggle/working/ice_site', wheels=os.path.join(ICE_PKG, 'wheels'),
                               extra_args=['--any-rdkit'])
    print('child-017 E1 molecules scored', sum(1 for v in E1_SCORES.values() if isinstance(v, dict) and any(x is not None for x in v.values())), flush=True)
except Exception as _e:
    E1_SCORES = {}
    print('child-017 E1 FAILED -> child-016 behaviour:', repr(_e), flush=True)
'''


def build():
    c16.build()                                   # writes the child-016 kernel; reuse its notebook as the base
    nb = json.loads((c16.OUT / f"{c16.SLUG}.ipynb").read_text(encoding="utf-8"))
    hits = [c for c in nb["cells"] if c["cell_type"] == "code" and MARK in "".join(c["source"])]
    assert len(hits) == 1
    s = "".join(hits[0]["source"])
    assert s.count(MARK) == 1 and s.count(OLD_TERM) == 1
    for name in ("cands", "items", "ICE_PKG", "gl_fuse", "te"):     # names the block relies on, defined earlier in cell 19
        assert s.split(MARK)[0].count(name) > 0, name
    s = s.replace(MARK, E1_BLOCK + MARK).replace(OLD_TERM, NEW_TERM)
    hits[0]["source"] = [s]
    nb["cells"][0] = {"cell_type": "markdown", "metadata": {}, "source": [__doc__]}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((c16.OUT / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb")
    if E1_DATASET not in meta["dataset_sources"]:
        meta["dataset_sources"].append(E1_DATASET)
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", OUT)


if __name__ == "__main__":
    build()
