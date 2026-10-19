"""child-051 = child-027 + the three SpectraForge changes (mayankraaz v53, claims 0.458+ over its 0.451 base), ported:

  dualgate : the PubChem promotion rule also fires when rel > 130 and pop_top >= 2.5 (one clause added in cell 22)
  runnerup : when engine 2's top-1 equals our final top-1, engine 2's first metric-distinct candidate among its ranks 2-6
             moves to final rank 2 (appended cell after E2R2; E2R2 already handles the disagreement case)
  shield   : when engine 1's library similarity lib_max >= 0.90, engine 1's base top-1 is put at final rank 1 (last cell)

    .venv/Scripts/python.exe EXP/EXP002/children/child-051/build.py                       # all three
    .venv/Scripts/python.exe EXP/EXP002/children/child-051/build.py runnerup,shield       # a subset (slug says which)

Logic copied from the SpectraForge diff against dmitriigluzdov's notebook (tmp/public_nb_1018, D-2026-10-18-10); credits:
mayankraaz (SpectraForge), flexonafft (runner-up hedge), antriksharya (engine-2 rank-2 insert). Commit runs fail loudly;
on the scoring rerun a failing appended cell keeps the previous submission.csv (as our E2R2 / GEN cells do).
Outputs: EXP/EXP002/kernels/c051_<parts>/ (Rafi id), tmp/c051_<parts>_rhrh/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c027_c026_fraggap/enveda-exp002-c027-c026-fraggap.ipynb"
RULE_OLD = "if (S is not None and float(S) > S_TAU and pop_top >= POP_TAU) or (rel > 150.0):"
RULE_NEW = ("if (S is not None and float(S) > S_TAU and pop_top >= POP_TAU) or (rel > 150.0) "
            "or (rel > 130.0 and pop_top >= 2.5):   # child-051 dual gate (SpectraForge)")
RUNNERUP_CELL = """# ---- child-051 runner-up (SpectraForge / flexonafft): when engine 2's top-1 equals our top-1, engine 2's first
# metric-distinct candidate among its ranks 2-6 moves to final rank 2. Runs after E2R2 (which handles disagreements).
_RU_STRICT = not bool(globals().get('IS_RERUN', True))
_rub = None
try:
    _rub = open('submission.csv', 'rb').read()
    _rus = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _rurows, _run = [], 0
    for _rum, _ruv in zip(_rus.molecule_id, _rus.smiles):
        _rut = [t for t in _ruv.split(';') if t]
        _rue = ENG.get(str(_rum)) if isinstance(ENG, dict) else None
        _rul = [s for s in ((_rue or {}).get('smiles') or []) if s and s != 'CCO']
        if _rut and _rul and _rut[0] != 'CCO':
            _k0 = metric_identity(_rut[0])
            if _k0 is not None and metric_identity(_rul[0]) == _k0:
                _ru = next((c for c in _rul[1:6] if metric_identity(c) is not None and metric_identity(c) != _k0), None)
                if _ru is not None:
                    _rk = metric_identity(_ru)
                    _rr = [t for t in _rut if metric_identity(t) != _rk]
                    _rut = (_rr[:1] + [_ru] + _rr[1:])[:25]
                    _run += 1
        _rurows.append((_rum, ';'.join(_rut) if _rut else _ruv))
    _rur = pd.DataFrame(_rurows, columns=['molecule_id', 'smiles'])
    assert list(_rur.molecule_id) == list(_rus.molecule_id) and _rur.molecule_id.is_unique
    assert _rur.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _rur.to_csv('submission.csv', index=False)
    print('RUNNERUP_APPLIED', json.dumps(dict(inserted=_run)), flush=True)
except Exception as _ruex:
    if _RU_STRICT:
        raise
    if _rub is not None:
        open('submission.csv', 'wb').write(_rub)
    print('RUNNERUP_FAILED -> previous file kept:', repr(_ruex), flush=True)
"""
SHIELD_CELL = """# ---- child-051 library shield (SpectraForge): engine 1's library similarity lib_max >= 0.90 -> engine 1's base
# top-1 at final rank 1. Last cell.
_SH_STRICT = not bool(globals().get('IS_RERUN', True))
_shb = None
try:
    _shb = open('submission.csv', 'rb').read()
    _shs = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _shrows, _shn = [], 0
    for _shm, _shv in zip(_shs.molecule_id, _shs.smiles):
        _sht = [t for t in _shv.split(';') if t]
        _shi = BASE.get(_shm) if isinstance(BASE, dict) else None
        if _shi is None and isinstance(BASE, dict):
            _shi = BASE.get(str(_shm))
        if _shi and len(_shi) > 2 and _shi[0] and float(_shi[2] or 0.0) >= 0.90 and _sht:
            _top = _shi[0][0]
            _tk = metric_identity(_top)
            if _tk is not None and metric_identity(_sht[0]) != _tk:
                _sht = ([_top] + [t for t in _sht if metric_identity(t) != _tk])[:25]
                _shn += 1
        _shrows.append((_shm, ';'.join(_sht) if _sht else _shv))
    _shr = pd.DataFrame(_shrows, columns=['molecule_id', 'smiles'])
    assert list(_shr.molecule_id) == list(_shs.molecule_id) and _shr.molecule_id.is_unique
    assert _shr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _shr.to_csv('submission.csv', index=False)
    print('SHIELD_APPLIED', json.dumps(dict(shielded=_shn)), flush=True)
except Exception as _shex:
    if _SH_STRICT:
        raise
    if _shb is not None:
        open('submission.csv', 'wb').write(_shb)
    print('SHIELD_FAILED -> previous file kept:', repr(_shex), flush=True)
"""
ALL = ("dualgate", "runnerup", "shield")


def build(parts=ALL, out_root=ROOT):
    parts = tuple(p for p in ALL if p in parts)
    assert parts, "no part selected"
    before = json.loads(SRC.read_text(encoding="utf-8"))
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    src = lambda c: "".join(c["source"])
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    assert "E2R2_APPLIED" in src(nb["cells"][code[-1]]), "child-027 must end with the E2R2 cell"
    changed = {0}
    if "dualgate" in parts:
        hit = [i for i in code if RULE_OLD in src(nb["cells"][i])]
        assert len(hit) == 1 and src(nb["cells"][hit[0]]).count(RULE_OLD) == 1, hit
        nb["cells"][hit[0]]["source"] = src(nb["cells"][hit[0]]).replace(RULE_OLD, RULE_NEW).splitlines(keepends=True)
        changed.add(hit[0])
    for name, cell in (("runnerup", RUNNERUP_CELL), ("shield", SHIELD_CELL)):
        if name in parts:
            nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                                    source=cell.splitlines(keepends=True)))
    tag = "-".join(parts) if parts != ALL else "all3"
    nb["cells"][0]["source"] = (f"child-051 ({tag}): child-027 + SpectraForge's {', '.join(parts)} (mayankraaz v53; credits in "
                                "children/child-051/build.py). Everything else is child-027.\n\n"
                                + src(nb["cells"][0])).splitlines(keepends=True)
    diff = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    n_new = sum(p in parts for p in ("runnerup", "shield"))
    assert sorted(diff) == sorted(changed) and len(nb["cells"]) == len(before["cells"]) + n_new, (diff, changed)
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c051-{tag}"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / f"EXP/EXP002/kernels/c051_{tag.replace('-', '_')}"),
                     ("rhrhrhrhrh", out_root / f"tmp/c051_{tag.replace('-', '_')}_rhrh")):
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, diff


if __name__ == "__main__":
    sel = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else ALL
    outs, diff = build(sel)
    print("child-051 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed cells", diff)
