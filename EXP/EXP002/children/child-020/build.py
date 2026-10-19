"""child-020: child-015 + GLACIER-E1 in the PubChem reorder only. No PubChem-lead gate.

child-016's gate scored public 0.415 (parent c015 0.439, c009 0.439). Children 017-019 include that gate, so they
are not submit candidates. This child is the E1 term from child-017 on the c015 parent: production GLACIER stays
pretrained on the main lists; E1 (all adducts) is a third term in the cross-formula PubChem reorder only,
z(pc_fz) + 1 z(ICE) + 1 z(GL) + 1 z(E1). Weight 1 was set before the weight-2 grid.

Leak-free PubChem-list MRR, cross-formula, HOLD-180, paired bootstrap vs ICE+GL (the c015 ordering):
  shards 0-3 (1,200): +0.030 [+0.023, +0.038]
  shards 4-7 (1,200, the other half): +0.045 [+0.037, +0.055]
Weight 2 vs weight 1 on that second half is +0.014 [+0.009, +0.020]. It is the next knob, not this child.

    python EXP/EXP002/children/child-020/build.py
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


c15 = _load("c15_build", ROOT / "EXP/EXP002/children/child-015/build.py")

SLUG = "enveda-exp002-c020-c015-e1pc"
OUT = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc"
E1_DATASET = "rafiurrahman01/enveda-glacier-ft"
MARK = "# ---- child-015: cross-formula PubChem reorder"
OLD_TERM = "+ C15_W_GL * _c15_z([_c15_val(_gl, x) for x in _lst]))"
NEW_TERM = ("+ C15_W_GL * _c15_z([_c15_val(_gl, x) for x in _lst])\n"
            "                  + C20_W_E1 * _c15_z([_c15_val(E1_SCORES.get(str(_m), {}), x) for x in _lst]))")

E1_BLOCK = r'''# ---- child-020: GLACIER-E1 (timsTOF fine-tune) on every adduct, for the PubChem reorder only
C20_W_E1, E1_SCORES = 1.0, {}
try:
    E1_PKG = os.path.dirname(find('enveda-glacier-ft/**/gl_runner.py'))
    _e1_items = ice_fuse.build_ice_input(te, cands, covered_only=False)   # all adducts, negative mode included
    print('child-020 E1 input molecules', len(_e1_items), 'candidates', sum(len(it['cands']) for it in _e1_items), flush=True)
    gc.collect(); torch.cuda.empty_cache()
    E1_SCORES = gl_fuse.run_gl(E1_PKG, _e1_items, workdir='/kaggle/working/e1_work', device='cuda', budget_s=1800,
                               site='/kaggle/working/ice_site', wheels=os.path.join(ICE_PKG, 'wheels'),
                               extra_args=['--any-rdkit'])
    print('child-020 E1 molecules scored', sum(1 for v in E1_SCORES.values() if isinstance(v, dict) and any(x is not None for x in v.values())), flush=True)
except Exception as _e:
    E1_SCORES = {}
    print('child-020 E1 FAILED -> child-015 behaviour:', repr(_e), flush=True)
'''


def build():
    c15.build()
    nb = json.loads((c15.OUT / f"{c15.SLUG}.ipynb").read_text(encoding="utf-8"))
    hits = [c for c in nb["cells"] if c["cell_type"] == "code" and MARK in "".join(c["source"])]
    assert len(hits) == 1
    s = "".join(hits[0]["source"])
    assert s.count(MARK) == 1 and s.count(OLD_TERM) == 1
    assert "child-016" not in s
    for name in ("cands", "ICE_PKG", "gl_fuse", "te"):
        assert s.split(MARK)[0].count(name) > 0, name
    s = s.replace(MARK, E1_BLOCK + MARK).replace(OLD_TERM, NEW_TERM)
    hits[0]["source"] = [s]
    nb["cells"][0] = {"cell_type": "markdown", "metadata": {}, "source": [__doc__]}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((c15.OUT / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb",
                is_private=True, enable_internet=False, enable_gpu=True)
    if E1_DATASET not in meta["dataset_sources"]:
        meta["dataset_sources"].append(E1_DATASET)
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", OUT)


if __name__ == "__main__":
    build()
