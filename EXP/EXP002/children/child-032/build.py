"""child-032 = child-028 + the expA96 class-aware rank-1 arbiter (and its one-candidate probe twin).

    .venv/Scripts/python.exe EXP/EXP002/children/child-032/build.py          # needs arbiter_model.json (arbiter_fit.py)

Changes vs child-028 (asserted; every other cell byte-identical):
  (1) stage cell: right after '# ---- end child-028 E1' (the point where the NPX validation kernels dump the ranking
      inputs) the arbiter's inputs are snapshotted: ARB_BASE (five-field post-popularity base lists), ARB_PC (PubChem
      channel lists before the within-formula rerank), ARB_ENG (engine-2 lists);
  (2) a final cell after the E2R2 cell: for each molecule the distinct candidates among the heads F (final top-1),
      F2, P (pre-fusion top-1), G (generated base top-1), C (PubChem top-1), E (engine-2 top-1) are scored by the refit
      logistic model (features exactly as harness/arbiter_study.py); if the best candidate is not F and beats F's
      probability by more than DELTA (0.10) it becomes rank 1, the rest keeps child-028's order (metric-identity
      de-dup, 25). Commit runs fail loudly; on the scoring rerun any error keeps the E2R2 file.
The probe twin adds one more final cell that keeps only each molecule's first candidate (PROBE_APPLIED).
Outputs: EXP/EXP002/kernels/c032_c028_arbiter/ and probe_arbiter_top1/ (Rafi ids) + tmp/*_rhrh copies.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c028_c027_e1all_lock/enveda-exp002-c028-c027-e1alllock.ipynb"
MODEL = Path(__file__).resolve().parent / "arbiter_model.json"
ANCHOR = "# ---- end child-028 E1\n"
SNAP = '''# ---- child-032 (expA96): the arbiter's inputs, captured where the NPX validation kernels dump the ranking inputs
import copy as _acopy
ARB_BASE = {str(_k): [list(_v[0]), list(_v[1]), _v[2], list(_v[3]), list(_v[4])] for _k, _v in BASE.items()}
ARB_PC = {str(_k): _acopy.deepcopy(_v) for _k, _v in (PC.items() if isinstance(PC, dict) else [])}
ARB_ENG = {str(_k): _acopy.deepcopy(_v) for _k, _v in (ENG.items() if isinstance(ENG, dict) else [])}
'''
ARB_CELL = r'''# ---- child-032 (expA96): class-aware rank-1 arbiter over the heads F / F2 / P / G / C / E. Final cell, after E2R2.
ARB_MODEL = __MODEL__
_ARB_STRICT = not bool(globals().get('IS_RERUN', True))
_ab = None
try:
    _ab = open('submission.csv', 'rb').read()
    _as = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _AF = list(ARB_MODEL['feats'])
    _AMU = np.asarray(ARB_MODEL['mean'], dtype=float); _ASD = np.asarray(ARB_MODEL['scale'], dtype=float)
    _AW = np.asarray(ARB_MODEL['coef'], dtype=float); _AB0 = float(ARB_MODEL['intercept']); _AD = float(ARB_MODEL['delta'])
    _AHEADS = ('F', 'F2', 'P', 'G', 'C', 'E')

    def _azmap(d):
        if not isinstance(d, dict):
            return {}
        v = {k: float(x) for k, x in d.items() if isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x)}
        if len(v) < 2:
            return {}
        a = np.asarray(list(v.values()))
        sd = a.std(ddof=1)
        return {k: (x - a.mean()) / sd for k, x in v.items()} if sd > 0 else {}

    def _acap(r):
        return float(min(r, 30)) if r is not None else 30.0

    def _arank(lst, k):
        return next((i for i, x in enumerate(lst[:30], 1) if metric_identity(x) == k), None)

    def _aget(d, m):
        if not isinstance(d, dict):
            return None
        return d.get(m) if m in d else d.get(int(m)) if str(m).isdigit() and int(m) in d else None

    _arows, _an, _ach = [], 0, 0
    for _amid, _av in zip(_as.molecule_id, _as.smiles):
        _m = str(_amid)
        _f = _av.split(';')
        _p = list((PREFUSION_LISTS.get(_m) if _m in PREFUSION_LISTS else _aget(PREFUSION_LISTS, _m)) or [])
        _eng = list(((ARB_ENG.get(_m) or {}).get('smiles')) or [])
        _b = ARB_BASE.get(_m) or [[], [], 0.0, [], []]
        _pc = ARB_PC.get(_m) or {}
        _pcl = list(_pc.get('pc') or [])
        _g = _b[0][0] if (_b[0] and len(_b) > 4 and _b[4] and str(_b[4][0]).endswith('|gen')) else None
        _heads = dict(F=_f[0] if _f else None, F2=_f[1] if len(_f) > 1 else None, P=_p[0] if _p else None, G=_g,
                      C=_pcl[0] if _pcl else None, E=_eng[0] if _eng else None)
        _lib = float(_b[2]) if len(_b) > 2 else 0.0
        _rel = float('nan')
        if _pcl:
            _fzt = _pc.get('fz_top') if _pc.get('fz_top') is not None else (_pc.get('pc_fz') or [None])[0]
            _bp = _pc.get('best_pool_fz')
            _rel = (float(_fzt) - float(_bp)) if _fzt is not None and _bp is not None and np.isfinite(_bp) else 1500.0
        _S = _pc.get('S'); _pop = float(_pc.get('top_pop') or 0.0)
        _prom = bool(_pcl) and _lib < 0.9 and (((_S is not None) and float(_S) > 6.0 and _pop >= 5.0)
                                               or (np.isfinite(_rel) and _rel > 150.0))
        _scs = list(_b[3]) if len(_b) > 3 else []
        _mol = dict(lib_max=_lib, rel=float(np.clip(_rel, -500, 1500)) if np.isfinite(_rel) else 0.0,
                    rel_missing=float(not np.isfinite(_rel)), S=float(_S) if _S is not None else 0.0,
                    pop=float(np.log1p(_pop)), promoted=float(_prom),
                    margin=float(_scs[0] - _scs[1]) if len(_scs) > 1 else 0.0, n_eng=float(len(_eng)),
                    has_gen=float(_g is not None))
        _z = {n: _azmap(_aget(sc, _m)) for n, sc in (('e1', E1_SCORES), ('gl', GL_SCORES), ('ice', ICE_SCORES))}
        _lk = {metric_identity(s): i for i, s in reversed(list(enumerate(_f[:30])))}
        _cands = {}
        for _h in _AHEADS:
            _s = _heads[_h]
            if _s is None:
                continue
            _k = metric_identity(_s)
            _c = _cands.setdefault(_k, dict(smiles=_s, flags=set()))
            _c['flags'].add(_h)
        _best, _pf, _fk = None, None, (metric_identity(_f[0]) if _f else None)
        for _k, _c in _cands.items():
            _s = _c['smiles']
            r = dict(_mol)
            for _h in _AHEADS:
                r['is_' + _h] = float(_h in _c['flags'])
            r['rk_final'] = _acap(_lk.get(_k, 29) + 1)
            r['rk_pre'] = _acap(_arank(_p, _k))
            r['rk_base'] = _acap(_arank(_b[0], _k))
            r['rk_pc'] = _acap(_arank(_pcl, _k))
            r['rk_eng'] = _acap(_arank(_eng, _k))
            for n in ('e1', 'gl', 'ice'):
                _zv = _z[n].get(_s)
                r['z_' + n] = float(_zv) if _zv is not None and np.isfinite(_zv) else 0.0
                r['z_' + n + '_missing'] = float(_zv is None or not np.isfinite(_zv))
            _x = (np.asarray([r[c] for c in _AF], dtype=float) - _AMU) / _ASD
            _prob = 1.0 / (1.0 + np.exp(-(float(_x @ _AW) + _AB0)))
            if _best is None or _prob > _best[1]:
                _best = (_k, _prob, _s)
            if _k == _fk:
                _pf = _prob
        _new = _f
        if _best is not None and _fk is not None and _best[0] != _fk and _best[1] - float(_pf or 0.0) > _AD:
            _new = ([_best[2]] + [t for t in _f if metric_identity(t) != _best[0]])[:25]
            _ach += 1
        _an += int(bool(_cands))
        _arows.append((_amid, ';'.join(_new)))
    _ar = pd.DataFrame(_arows, columns=['molecule_id', 'smiles'])
    assert list(_ar.molecule_id) == list(_as.molecule_id) and _ar.molecule_id.is_unique
    assert _ar.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _ar.to_csv('submission.csv', index=False)
    print('ARB_APPLIED', json.dumps(dict(molecules=_an, changed_top1=_ach, delta=_AD)), flush=True)
except Exception as _aex:
    if _ARB_STRICT:
        raise
    if _ab is not None:
        open('submission.csv', 'wb').write(_ab)
    print('ARB_FAILED -> E2R2 file kept:', repr(_aex), flush=True)
'''
PROBE_CELL = '''# ---- probe twin of child-032: one candidate per molecule (the arbiter's rank 1). NOT a final pick.
_ps = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
_ps['smiles'] = _ps.smiles.map(lambda v: v.split(';')[0])
assert _ps.molecule_id.is_unique and (_ps.smiles.str.len() > 0).all()
_ps.to_csv('submission.csv', index=False)
print('PROBE_APPLIED', json.dumps(dict(head='arbiter', rows=len(_ps))), flush=True)
'''


def build(out_root=ROOT, model_path=MODEL):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    src = lambda c: "".join(c["source"])
    before = json.loads(SRC.read_text(encoding="utf-8"))
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    hits = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code" and ANCHOR in src(c)]
    assert len(hits) == 1 and src(nb["cells"][hits[0]]).count(ANCHOR) == 1
    nb["cells"][hits[0]]["source"] = src(nb["cells"][hits[0]]).replace(ANCHOR, ANCHOR + SNAP).splitlines(keepends=True)
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    assert "e2r2" in src(nb["cells"][code[-1]]).lower(), "parent's last code cell must be the E2R2 cell"
    cell = ARB_CELL.replace("__MODEL__", json.dumps(model))
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=cell.splitlines(keepends=True)))
    nb["cells"][0]["source"] = ("child-032: child-028 + the expA96 class-aware rank-1 arbiter (DELTA 0.10). Everything "
                                "else is child-028.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) + 1 and changed == [0, hits[0]], changed
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
    outs = []
    for kind, extra in (("c032_c028_arbiter", None), ("probe_arbiter_top1", PROBE_CELL)):
        b = json.loads(json.dumps(nb))
        if extra:
            b["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                                   source=extra.splitlines(keepends=True)))
        for c in b["cells"]:
            if c["cell_type"] == "code":
                compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
        slug = "enveda-exp002-c032-c028-arbiter" if not extra else "enveda-exp002-probe-arbiter-top1"
        for owner, d in (("rafiurrahman01", out_root / f"EXP/EXP002/kernels/{kind}"), ("rhrhrhrhrh", out_root / f"tmp/{kind}_rhrh")):
            m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
            if owner == "rhrhrhrhrh":
                m["dataset_sources"] = [x.replace("rafiurrahman01/enveda-glacier-ft", "rhrhrhrhrh/enveda-glacier-ft")
                                        for x in meta["dataset_sources"]]
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{slug}.ipynb").write_text(json.dumps(b, indent=1), encoding="utf-8")
            (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
            outs.append(d)
    return outs, changed


if __name__ == "__main__":
    outs, changed = build()
    print("child-032 + probe twin built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed, "+ final ARB cell")
