"""child-041 = child-027 + library-gated engine-1 generator config D (expA106).

    .venv/Scripts/python.exe EXP/EXP002/children/child-041/build.py

Use only after harness/gen_gate_c027_study.py genD (expA106, pre-registered) reports a candidate.
Gate (exactly the study's): per molecule, engine 1 runs with config D (30 spectral parents, min sim 0.15, <= 60 per
parent, <= 600); if its lib_max >= 0.80 the molecule is run again with config A (the child-027 default) and that result
is kept. lib_max does not depend on the generator (checked on 750 panel molecules), so this equals "A if lib_max >= 0.80
else D". Engine.run and V1FE.run read E.cfg at call time (casmi/engine.py, v1engine.py), so swapping E.cfg is enough.
Changes vs child-027 (asserted; every other cell byte-identical): cell 0 header; the engine cell (two config objects
after the Engine line, the Engine line itself untouched); the base-list cell (the V.run call wrapped by the gate, plus a
count line). Outputs: EXP/EXP002/kernels/c041_c027_gendgate/ (Rafi id), tmp/c041_c027_gendgate_rhrh/ (rhrh id).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c027_c026_fraggap/enveda-exp002-c027-c026-fraggap.ipynb"
_s = importlib.util.spec_from_file_location("gen_patch_c041", ROOT / "EXP/EXP002/patches/gen_patch.py")
GP = importlib.util.module_from_spec(_s)
_s.loader.exec_module(GP)
GATE_T = 0.80
ENGINE_LINE = "E = Engine(L, P, tfp, EngineCfg(generate=True), bank)\n"
RUN_OLD = ("            C, X, F, names, info = V.run(spectra, target)\n"
           "            lib_max = float(info.get('lib_max', 0.0))\n")
RUN_NEW = ("            E.cfg = _C41_CFG_D                    # child-041 (expA106): config D first\n"
           "            C, X, F, names, info = V.run(spectra, target)\n"
           "            lib_max = float(info.get('lib_max', 0.0))\n"
           f"            if lib_max >= {GATE_T}:                # library-matched molecule: config A exactly (lib_max is generator-independent)\n"
           "                E.cfg = _C41_CFG_A\n"
           "                C, X, F, names, info = V.run(spectra, target)\n"
           "                lib_max = float(info.get('lib_max', 0.0))\n"
           "                _C41_N_A += 1\n")
TAIL_OLD = "print('errors', n_err, '| popularity re-ranked lists', n_pp)\n"
TAIL_NEW = (TAIL_OLD + "print('child-041 gated generator: molecules rerun with config A (lib_max >= "
            f"{GATE_T})', _C41_N_A, 'of', len(mols), flush=True)\n")


def build(out_root=ROOT):
    src = lambda c: "".join(c["source"])
    kw = GP.engine_kwargs("D")
    before = json.loads(SRC.read_text(encoding="utf-8"))
    nb = json.loads(SRC.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    eng = [i for i in code if ENGINE_LINE in src(nb["cells"][i])]
    run = [i for i in code if RUN_OLD in src(nb["cells"][i])]
    assert len(eng) == 1 and len(run) == 1 and eng[0] != run[0]
    e = src(nb["cells"][eng[0]])
    assert e.count(ENGINE_LINE) == 1
    cfg_lines = ("import dataclasses as _c41_dc\n_C41_CFG_A = E.cfg   # child-041 (expA106): the child-027 config\n"
                 f"_C41_CFG_D = _c41_dc.replace(E.cfg, {', '.join(f'{k}={v!r}' for k, v in kw.items())})   # config D\n")
    nb["cells"][eng[0]]["source"] = e.replace(ENGINE_LINE, ENGINE_LINE + cfg_lines).splitlines(keepends=True)
    r = src(nb["cells"][run[0]])
    assert r.count(RUN_OLD) == 1 and r.count(TAIL_OLD) == 1 and r.count("BASE, n_err = {}, 0\n") == 1
    r = (r.replace(RUN_OLD, RUN_NEW).replace(TAIL_OLD, TAIL_NEW)
          .replace("BASE, n_err = {}, 0\n", "BASE, n_err = {}, 0\n_C41_N_A = 0\n"))
    nb["cells"][run[0]]["source"] = r.splitlines(keepends=True)
    nb["cells"][0]["source"] = (f"child-041: child-027 + engine-1 generator config D {kw} for molecules with lib_max < {GATE_T}, "
                                "config A otherwise (expA106). Everything else is child-027.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
    changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
    assert len(nb["cells"]) == len(before["cells"]) and changed == sorted([0, eng[0], run[0]]), changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
    slug = "enveda-exp002-c041-c027-gendgate"
    meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
    outs = []
    for owner, d in (("rafiurrahman01", out_root / "EXP/EXP002/kernels/c041_c027_gendgate"),
                     ("rhrhrhrhrh", out_root / "tmp/c041_c027_gendgate_rhrh")):
        m = dict(meta, id=f"{owner}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
        (d / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        outs.append(d)
    return outs, changed


if __name__ == "__main__":
    outs, changed = build()
    print("child-041 built ->", [str(o.relative_to(ROOT)) for o in outs], "| changed", changed)
