"""child-048 = <base> + the expA117 H3 hedge: when the final top-1 is not a generated structure, engine 1's first generated
candidate (base-list order) goes to final rank 3 unless it is already in the top 3. One recording line in the base-list
cell and one final cell after the GEN(r2) cell; nothing else changes.

    .venv/Scripts/python.exe EXP/EXP002/children/child-048/build.py c042     # base child-042 (config D; primary stack)
    .venv/Scripts/python.exe EXP/EXP002/children/child-048/build.py c040     # base child-040 (config A)

expA117 (harness/gen_hedge_study.py, pre-registered ~22:00 UTC 17 Oct) chose H3 by its rule. On the child-042 composition:
class-3 sim +0.0146 [+0.0083,+0.0213] (21W/2L), NPX dbdrop +0.0089, NPX lib -0.0007, nospece2 -0.0021. On child-040: class-3
+0.0154, dbdrop +0.0088, lib -0.0007, nospece2 -0.0011.
Parity: harness/arbiter_parity.py with ARB_NOC=1 ARB_GENR2=1 ARB_GEN3=1 (+ ARB_TAG=genD and child-042's model for c042).
Outputs: EXP/EXP002/kernels/c048_<base>_gen3/ (Rafi id), tmp/c048_<base>_gen3_rhrh/.
"""
from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASES = {"c040": "c040_c027_arbnoc_genr2", "c042": "c042_c040_gend"}
ANCHOR = "print('generated base top-1 molecules', len(GEN_TOP), flush=True)\n"
GEN3_LINE = """# child-048 (expA117 H3): engine 1's generated candidates in base-list order, recorded with GEN_TOP
GEN_GEN = {str(m): [s for s, t in zip(v[0], v[4]) if str(t).endswith('|gen')] for m, v in BASE.items()
           if v[0] and len(v) > 4 and v[4] and any(str(t).endswith('|gen') for t in v[4])}
print('molecules with generated base candidates', len(GEN_GEN), flush=True)
"""
GEN3_CELL = """# ---- child-048 (expA117 H3): engine 1's first generated candidate -> final rank 3 when the final top-1 is not generated.
# Final cell, after the GEN(r2) cell.
_G3_STRICT = not bool(globals().get('IS_RERUN', True))
_g3b = None
try:
    _g3b = open('submission.csv', 'rb').read()
    _g3s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _g3rows, _g3n, _g3ch = [], 0, 0
    for _g3m, _g3v in zip(_g3s.molecule_id, _g3s.smiles):
        _g3t = _g3v.split(';')
        _g3l = GEN_GEN.get(str(_g3m)) or []
        if _g3l and _g3t and metric_identity(_g3t[0]) not in {metric_identity(s) for s in _g3l}:
            _g3g = _g3l[0]
            _g3k = metric_identity(_g3g)
            _g3cur = next((i for i, s in enumerate(_g3t[:25], 1) if metric_identity(s) == _g3k), None)
            if _g3cur is None or _g3cur > 3:
                _g3r = [s for s in _g3t if metric_identity(s) != _g3k]
                _g3new = (_g3r[:2] + [_g3g] + _g3r[2:])[:25]
                _g3ch += int(_g3new != _g3t)
                _g3t = _g3new
            _g3n += 1
        _g3rows.append((_g3m, ';'.join(_g3t)))
    _g3r = pd.DataFrame(_g3rows, columns=['molecule_id', 'smiles'])
    assert list(_g3r.molecule_id) == list(_g3s.molecule_id) and _g3r.molecule_id.is_unique
    assert _g3r.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _g3r.to_csv('submission.csv', index=False)
    print('GEN3_APPLIED', json.dumps(dict(eligible=_g3n, changed=_g3ch, with_generated=len(GEN_GEN))), flush=True)
except Exception as _g3ex:
    if _G3_STRICT:
        raise
    if _g3b is not None:
        open('submission.csv', 'wb').write(_g3b)
    print('GEN3_FAILED -> GEN(r2) file kept:', repr(_g3ex), flush=True)
"""


def build(base="c042", out_root=ROOT):
    folder = ROOT / "EXP/EXP002/kernels" / BASES[base]
    src_nb = next(folder.glob("*.ipynb"))
    before = json.loads(src_nb.read_text(encoding="utf-8"))
    nb = json.loads(src_nb.read_text(encoding="utf-8"))
    src = lambda c: "".join(c["source"])
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    hit = [i for i in code if ANCHOR in src(nb["cells"][i])]
    assert len(hit) == 1, hit
    s = src(nb["cells"][hit[0]])
    assert s.count(ANCHOR) == 1 and "GEN_GEN" not in s
    nb["cells"][hit[0]]["source"] = s.replace(ANCHOR, ANCHOR + GEN3_LINE).splitlines(keepends=True)
    last = src(nb["cells"][code[-1]])
    assert "GEN_APPLIED" in last and "GEN_MODE = 'r2'" in last, "the base must end with the GEN(r2) cell"
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=GEN3_CELL.splitlines(keepends=True)))
    nb["cells"][0]["source"] = ("child-048: " + base + " + the expA117 H3 hedge (engine 1's first generated candidate at final "
                                "rank 3 when the final top-1 is not generated). Everything else is " + base + ".\n\n"
                                + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) + 1 and changed == sorted({0, hit[0]}), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((folder / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c048-{base}-gen3"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / f"EXP/EXP002/kernels/c048_{base}_gen3"),
                     ("rhrhrhrhrh", out_root / f"tmp/c048_{base}_gen3_rhrh")):
        ds = list(meta["dataset_sources"])
        if owner == "rhrhrhrhrh":
            ds = [x.replace("rafiurrahman01/enveda-glacier-ft", "rhrhrhrhrh/enveda-glacier-ft") for x in ds]
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", dataset_sources=ds)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    b = sys.argv[1] if len(sys.argv) > 1 else "c042"
    outs, changed = build(b)
    print("child-048 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed cells", changed, "+ GEN3 cell")
