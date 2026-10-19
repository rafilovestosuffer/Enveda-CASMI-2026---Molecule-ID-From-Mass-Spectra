"""child-035 = child-033 + the expA100 rank-2 hedge inside the arbiter cell.

    .venv/Scripts/python.exe EXP/EXP002/children/child-035/build.py      # uses child-033/arbiter_model.json (c027r refit)

Built from child-027 exactly like child-033 (E1 inference block for features + snapshot before the base-list loop, the
arbiter as the final cell, E1 dataset attached) except the ARB cell: after the rank-1 decision, H2 = the most probable
candidate among the heads other than the new rank 1; if H2 is not already at rank 2 and its probability >= 0.20
(pre-registered in harness/arbiter_r2_study.py, not tuned) it moves to rank 2 (other occurrence removed, cut to 25).
The ARB-cell edit is three exact insertions into child-032's ARB_CELL (asserted). child-033's folders are not touched.
Outputs: EXP/EXP002/kernels/c035_c027_arbr2/ (Rafi id), tmp/c035_c027_arbr2_rhrh/. Parity: arbiter_parity.py, ARB_R2=1.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_s = importlib.util.spec_from_file_location("c033_for_c035", ROOT / "EXP/EXP002/children/child-033/build.py")
C33 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C33)
P2 = 0.20
E1 = "        _best, _pf, _fk = None, None, (metric_identity(_f[0]) if _f else None)\n"
E2 = "            if _k == _fk:\n                _pf = _prob\n"
E3 = "        _an += int(bool(_cands))\n"
R2_BLOCK = (f"        # child-035 (expA100): rank-2 hedge, most probable other head at rank 2 if its probability >= {P2}\n"
            "        if _new:\n"
            "            _k1 = metric_identity(_new[0])\n"
            "            _rest = sorted(((p, k, s) for k, (p, s) in _probs.items() if k != _k1), key=lambda t: -t[0])\n"
            f"            if _rest and _rest[0][0] >= {P2} and (len(_new) < 2 or metric_identity(_new[1]) != _rest[0][1]):\n"
            "                _new = ([_new[0], _rest[0][2]] + [t for t in _new[1:] if metric_identity(t) != _rest[0][1]])[:25]\n"
            "                _ar2 += 1\n")


def r2_cell():
    c = C33.C32.ARB_CELL
    for e in (E1, E2, E3, "    _arows, _an, _ach = [], 0, 0\n"):
        assert c.count(e) == 1, e
    c = c.replace(E1, E1 + "        _probs = {}\n")
    c = c.replace(E2, E2 + "            _probs[_k] = (_prob, _s)\n")
    c = c.replace(E3, R2_BLOCK + E3)
    c = c.replace("    _arows, _an, _ach = [], 0, 0\n", "    _arows, _an, _ach, _ar2 = [], 0, 0, 0\n")
    old = "print('ARB_APPLIED', json.dumps(dict(molecules=_an, changed_top1=_ach, delta=_AD)), flush=True)"
    assert c.count(old) == 1
    c = c.replace(old, "print('ARB_APPLIED', json.dumps(dict(molecules=_an, changed_top1=_ach, rank2_inserted=_ar2, "
                       f"delta=_AD, p2={P2})), flush=True)")
    return c


def build(out_root=ROOT, model_path=C33.MODEL):
    model = json.loads(Path(model_path).read_text(encoding="utf-8"))
    assert "c027r" in model.get("rule", ""), "child-035 needs the c027r-base refit"
    src = lambda c: "".join(c["source"])
    before = json.loads(C33.SRC.read_text(encoding="utf-8"))
    nb = json.loads(C33.SRC.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    stage = [i for i in code if "def gl_of(m):" in src(nb["cells"][i])]
    assert len(stage) == 1
    s = src(nb["cells"][stage[0]])
    assert s.count(C33.LOOP) == 1 and "E1_SCORES" not in s
    nb["cells"][stage[0]]["source"] = s.replace(C33.LOOP, C33.e1_block() + C33.C32.SNAP + C33.LOOP).splitlines(keepends=True)
    assert "e2r2" in src(nb["cells"][code[-1]]).lower()
    nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                            source=r2_cell().replace("__MODEL__", json.dumps(model)).splitlines(keepends=True)))
    nb["cells"][0]["source"] = ("child-035: child-027 + E1 inference (arbiter features only) + the expA99 arbiter + the "
                                "expA100 rank-2 hedge (DELTA 0.10, P2 0.20). Everything else is child-027.\n\n"
                                + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) + 1 and changed == [0, stage[0]], changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    meta = json.loads((C33.SRC.parent / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-c035-c027-arbr2"
    outs = []
    for owner, d in (("rafiurrahman01", out_root / "EXP/EXP002/kernels/c035_c027_arbr2"),
                     ("rhrhrhrhrh", out_root / "tmp/c035_c027_arbr2_rhrh")):
        e1ds = C33.E1_DS if owner == "rafiurrahman01" else "rhrhrhrhrh/enveda-glacier-ft"
        ds = [x for x in meta["dataset_sources"] if not x.endswith("/enveda-glacier-ft")] + [e1ds]
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", dataset_sources=ds)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    outs, changed = build()
    print("child-035 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed, "+ final ARB(r2) cell")
