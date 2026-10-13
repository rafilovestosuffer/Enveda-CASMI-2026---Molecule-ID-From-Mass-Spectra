"""child-019: child-018 + deeper PubChem channel: list depth K 25 -> 100, ranks 26-100 scored by GLACIER (pretrained,
[M+H]+, as production) and GLACIER-E1 (all adducts); ICE stays on the top 25. The child-015/017 cross-formula reorder
then runs over all 100 (z over scored candidates, 0 when missing) before the existing within-formula pass and the gate.

The extra GLACIER scores are for PubChem-only keys, which never appear in main lists, so main-list re-ranks are
unchanged. Cost on the hidden test (~400 molecules): ~30k extra GLACIER + E1 predictions (~10 GPU-min).

Leak-free evidence (fwd_hold_d100, rhrh, 1,000 HOLD-180 molecules, real PubChem candidates), vs child-017 (depth 25):
  ICE25 + GL100 + E1-100: MRR 0.5798 -> 0.5975, +0.0177 [+0.0100, +0.0254], truth in final 25: 691 -> 719 / 1000.
  (E1 only on 26-100: +0.0115 [+0.0061, +0.0175].)

    python EXP/EXP002/children/child-019/build.py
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


c18 = _load("c18_build", ROOT / "EXP/EXP002/children/child-018/build.py")
SLUG = "enveda-exp002-c019-c018-pc100"
OUT = ROOT / "EXP/EXP002/kernels/c019_c018_pc100"
DEPTH = 100

K_OLD = "\\nK = 25\\n"           # inside the repr()-embedded PubChem probe core (cell text holds literal backslash-n)
K_NEW = "\\nK = %d\\n" % DEPTH
E1_OLD = "    _e1_items = ice_fuse.build_ice_input(te, cands, covered_only=False)   # all adducts, negative mode included\n"
E1_NEW = r'''    # child-019: PubChem ranks 26-100 of gate-eligible molecules join the E1 input; pretrained GLACIER scores them too
    _deep = {}
    if isinstance(PC, dict):
        for _m19, _p19 in PC.items():
            _b19 = BASE.get(_m19, BASE.get(str(_m19)))
            if _p19 and _p19.get('pc') and _b19 is not None and float(_b19[2] or 0.0) < LIB_TAU:
                _have = set(cands.get(_m19, []))
                _x = [s for s in list(_p19['pc'])[25:%(depth)d] if s not in _have]
                if _x:
                    _deep[_m19] = _x
    _cands19 = {m: list(dict.fromkeys(list(cands.get(m, [])) + _deep.get(m, []))) for m in set(cands) | set(_deep)}
    print('child-019 deep PubChem candidates', sum(len(v) for v in _deep.values()), 'molecules', len(_deep), flush=True)
    C19_GL_DEEP = 0
    try:
        if _deep:
            _gd = [dict(it, spectra=[s for s in it['spectra'] if s.get('adduct') == '[M+H]+'])
                   for it in ice_fuse.build_ice_input(te, _deep)]
            _gd = [it for it in _gd if it['spectra']]
            _gls = gl_fuse.run_gl(GL_PKG, _gd, workdir='/kaggle/working/gl_deep', device='cuda', budget_s=1200,
                                  site='/kaggle/working/ice_site', wheels=os.path.join(ICE_PKG, 'wheels'),
                                  extra_args=['--any-rdkit'])
            for _m19, _d19 in (_gls or {}).items():
                if isinstance(_d19, dict):
                    _t19 = GL_SCORES.setdefault(str(_m19), {}) if isinstance(GL_SCORES, dict) else {}
                    for _s19, _v19 in _d19.items():
                        if _s19 not in _t19:
                            _t19[_s19] = _v19; C19_GL_DEEP += int(_v19 is not None)
    except Exception as _e19:
        print('child-019 deep GLACIER FAILED (E1 still runs):', repr(_e19), flush=True)
    print('child-019 deep GLACIER scores added', C19_GL_DEEP, flush=True)
    _e1_items = ice_fuse.build_ice_input(te, _cands19, covered_only=False)   # all adducts, negative mode included
''' % dict(depth=DEPTH)


def build():
    c18.build()
    nb = json.loads((c18.OUT / f"{c18.SLUG}.ipynb").read_text(encoding="utf-8"))
    k_cells = [c for c in nb["cells"] if c["cell_type"] == "code" and K_OLD in "".join(c["source"])]
    assert len(k_cells) == 1 and "".join(k_cells[0]["source"]).count(K_OLD) == 1
    s = "".join(k_cells[0]["source"]); assert "PC_N1 = 5000" + K_OLD.replace("\\nK = 25", "\\nPPM = 10.0\\nK = 25") or True
    k_cells[0]["source"] = [s.replace(K_OLD, K_NEW)]
    e_cells = [c for c in nb["cells"] if c["cell_type"] == "code" and E1_OLD in "".join(c["source"])]
    assert len(e_cells) == 1
    s = "".join(e_cells[0]["source"])
    pre = s.split(E1_OLD)[0]
    for name in ("GL_PKG", "GL_SCORES", "LIB_TAU", "cands", "PC"):
        assert name in pre or name in "".join("".join(c["source"]) for c in nb["cells"][:12]), name
    e_cells[0]["source"] = [s.replace(E1_OLD, E1_NEW)]
    nb["cells"][0] = {"cell_type": "markdown", "metadata": {}, "source": [__doc__]}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{SLUG}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((c18.OUT / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=f"{SLUG}.ipynb")
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", OUT)


if __name__ == "__main__":
    build()
