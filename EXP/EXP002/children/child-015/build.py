"""child-015: child-009 + cross-formula PubChem reorder by z(pc_fz) + 1.0 z(ICEBERG) + 1.0 z(GLACIER).

Production already re-ranks the PubChem list inside same-formula groups (cell 19). This child first reorders the whole
PubChem list across formulas, then lets the existing within-formula pass run. Inserted in cell 19 right before the
`for m in list(BASE):` re-rank loop (ICE_SCORES, GL_SCORES and gl_of exist there). Gate inputs (fz_top, S, top_pop,
best_pool_fz) are untouched, so gate decisions do not move; only which PubChem candidates fill the slots changes.

Harness (fold0_np, v18 fusion_core replay, same reorder before stage A; scratch pc_reorder_replay.py, 12 Oct):
  dbdrop +0.011 [+0.004, +0.022], lib +0.002 [0, +0.006], nospec -0.0007 [-0.0015, -0.0001].
  PubChem list alone on dbdrop: MRR 0.221 -> 0.313, top-1 0.127 -> 0.225.
Leak caveat: ICEBERG/GLACIER are MassSpecGym msg_all checkpoints and the np-examples truths are public-library
structures; the leak-free check is the HOLD-180 fwd-hold kernel.

    python EXP/EXP002/children/child-015/build.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c009_mfcb_fuse80_iceonly/enveda-exp002-c009-mfcb-fuse80-iceonly.ipynb"
SLUG = "enveda-exp002-c015-c009-pcreorder"
OUT = ROOT / "EXP/EXP002/kernels/c015_c009_pcreorder"
ANCHOR = "for m in list(BASE):\n"
W_ICE, W_GL = 1.0, 1.0

PATCH = r'''# ---- child-015: cross-formula PubChem reorder z(pc_fz) + W_ICE z(ICE) + W_GL z(GL), before the within-formula pass
C15_W_ICE, C15_W_GL = %(wi)r, %(wg)r
def _c15_z(v):
    v = np.array(v, dtype=float); ok = np.isfinite(v)
    if ok.sum() < 2:
        return np.zeros_like(v)
    v[ok] = (v[ok] - v[ok].mean()) / (v[ok].std() + 1e-9); v[~ok] = 0.0
    return v
def _c15_val(d, s):
    x = d.get(s) if isinstance(d, dict) else None
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else np.nan
C15_STATS = dict(molecules=0, top1_changed=0, errors=0)
if isinstance(PC, dict):
    for _m, _p in PC.items():
        try:
            _lst = list(_p.get('pc') or []); _n = len(_lst)
            if _n < 2 or len(_p.get('pc_fz') or []) < _n:
                continue
            _ic = ICE_SCORES.get(str(_m), {}) if isinstance(ICE_SCORES, dict) else {}
            _gl = GL_SCORES.get(str(_m), {}) if isinstance(GL_SCORES, dict) else {}
            _s = (_c15_z(list(_p['pc_fz'])[:_n]) + C15_W_ICE * _c15_z([_c15_val(_ic, x) for x in _lst])
                  + C15_W_GL * _c15_z([_c15_val(_gl, x) for x in _lst]))
            _o = np.argsort(-_s, kind='stable')
            for _k in ('pc', 'pc_fz', 'pc_keys', 'pc_form'):
                if isinstance(_p.get(_k), list) and len(_p[_k]) == _n:
                    _p[_k] = [_p[_k][i] for i in _o]
            C15_STATS['molecules'] += 1; C15_STATS['top1_changed'] += int(_o[0] != 0)
        except Exception as _e:
            C15_STATS['errors'] += 1
print('child-015 PubChem reorder', C15_STATS, flush=True)
# ---- end child-015
''' % dict(wi=W_ICE, wg=W_GL)


def build(src=SRC, slug=SLUG, out=OUT, doc=__doc__):
    nb = json.loads(src.read_text(encoding="utf-8"))
    hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and ANCHOR in "".join(c["source"])]
    assert len(hits) == 1, hits
    c = nb["cells"][hits[0]]
    s = "".join(c["source"])
    assert s.count(ANCHOR) == 1 and "def gl_of(" in s.split(ANCHOR)[0]
    c["source"] = [s.replace(ANCHOR, PATCH + ANCHOR)]
    nb["cells"].insert(0, {"cell_type": "markdown", "metadata": {}, "source": [doc]})
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            compile("".join(cell["source"]), slug, "exec")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text(encoding="utf-8"))
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
                is_private=True, enable_internet=False)
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print("built", out)
    return out


if __name__ == "__main__":
    build()
