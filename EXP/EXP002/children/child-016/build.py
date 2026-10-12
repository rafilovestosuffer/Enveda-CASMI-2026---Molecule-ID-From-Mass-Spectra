"""child-016: child-015 + learned PubChem-lead gate (logistic, no f.z features), final cell.

When P(PubChem #1 beats the pipeline) > 0.7, the PubChem #1 candidate (after the child-015 reorder and the
within-formula pass) goes to rank 1 of the final list; the rest follows in order, deduplicated by metric identity.
Features (gate_study.per_molecule definitions): lib_max; max ICE / GLACIER score over the base top-3 (ice_b, gl_b)
and the PubChem top-3 (ice_p, gl_p); ice_d = ice_p - ice_b; gl_d = gl_p - gl_b. Missing -> training median.
Fitted on 729 fold0_np rows (lib / nospec / dbdrop with the same reorder): gate_params.json.

Harness, GroupKFold by molecule, threshold 0.7, vs child-015 replay:
  lib +0.000 [0, 0], nospec -0.0036 [-0.009, -0.000], dbdrop +0.024 [+0.009, +0.041].
Leak caveat as child-015 (forward models may have seen the np-examples truths); HOLD-180 decides the keep.

    python EXP/EXP002/children/child-016/build.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "EXP/EXP002/children/child-015"))
import build as c15  # noqa: E402

SLUG = "enveda-exp002-c016-c015-gate"
OUT = ROOT / "EXP/EXP002/kernels/c016_c015_gate"

CELL = r'''# ---- child-016: learned PubChem-lead gate (last pass; earlier overlays already wrote submission.csv)
C16 = %(params)s
def _c16_mx(d, lst):
    v = [d.get(x) for x in lst] if isinstance(d, dict) else []
    v = [float(x) for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return max(v) if v else np.nan
def _c16_key(s):
    try:
        k = metric_identity(s)
    except Exception:
        k = None
    return k if k is not None else s
_c16_sub = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
_c16_rows, C16_STATS = [], dict(scored=0, lead=0, top1_changed=0, errors=0)
for _mid, _smi in zip(_c16_sub.molecule_id, _c16_sub.smiles):
    _vs = [x for x in str(_smi).split(';') if x and x != 'CCO']
    try:
        _b = BASE.get(_mid, BASE.get(str(_mid)))
        _p = PC.get(_mid, PC.get(str(_mid))) if isinstance(PC, dict) else None
        if _b is not None and _p and _p.get('pc') and _vs:
            _ic = ICE_SCORES.get(str(_mid), {}) if isinstance(ICE_SCORES, dict) else {}
            _gl = GL_SCORES.get(str(_mid), {}) if isinstance(GL_SCORES, dict) else {}
            _bt, _pt = list(_b[0])[:3], list(_p['pc'])[:3]
            _f = dict(lib_max=float(_b[2] or 0.0), ice_b=_c16_mx(_ic, _bt), ice_p=_c16_mx(_ic, _pt),
                      gl_b=_c16_mx(_gl, _bt), gl_p=_c16_mx(_gl, _pt))
            _f['ice_d'] = _f['ice_p'] - _f['ice_b']; _f['gl_d'] = _f['gl_p'] - _f['gl_b']
            _x = np.array([_f[k] if np.isfinite(_f[k]) else C16['median'][i] for i, k in enumerate(C16['features'])])
            _z = (_x - np.array(C16['mu'])) / np.array(C16['sd'])
            _pr = 1.0 / (1.0 + np.exp(-(float(np.dot(_z, C16['coef'])) + C16['intercept'])))
            C16_STATS['scored'] += 1
            if _pr > C16['threshold']:
                _lead = list(_p['pc'])[:C16['k_lead']]
                _new, _seen = [], set()
                for _s in _lead + _vs:
                    _k = _c16_key(_s)
                    if _k in _seen:
                        continue
                    _seen.add(_k); _new.append(_s)
                C16_STATS['lead'] += 1; C16_STATS['top1_changed'] += int(_new[:1] != _vs[:1])
                _vs = _new
    except Exception as _e:
        C16_STATS['errors'] += 1
    _c16_rows.append((_mid, ';'.join(_vs[:25]) if _vs else 'CCO'))
_c16_out = pd.DataFrame(_c16_rows, columns=['molecule_id', 'smiles'])
assert list(_c16_out.molecule_id) == list(_c16_sub.molecule_id)
assert _c16_out.smiles.map(lambda s: 1 <= len(s.split(';')) <= 25).all()
_c16_out.to_csv('submission.csv', index=False)
print('child-016 PubChem-lead gate', C16_STATS, flush=True)
'''


def build():
    params = json.loads((HERE / "gate_params.json").read_text(encoding="utf-8"))
    params.pop("source", None)
    cell = CELL % dict(params=json.dumps(params))
    out = c15.build(slug=SLUG, out=OUT, doc=__doc__)
    path = out / f"{SLUG}.ipynb"
    nb = json.loads(path.read_text(encoding="utf-8"))
    last = max(i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code")
    assert "Consensus backfill" in "".join(nb["cells"][last]["source"])  # c009's final writer
    nb["cells"].append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": [cell]})
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(c["source"]), SLUG, "exec")
    path.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    print("built", out)


if __name__ == "__main__":
    build()
