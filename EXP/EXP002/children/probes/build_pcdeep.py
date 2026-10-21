"""Lean CPU 'pcdeep' probes (NOT submission candidates, D-2026-10-22-04): the submission = the PubChem-only channel's
list alone (25 PubChem structures outside the train+COCONUT pool), ordered by FPNet A + B + our DreamsFP-v2 r2b
(child-054's patch, checkpoint dfp_v2_r2b_s18000.pt). Read against probe pcsub-c027 (0.043 = 5.5 public molecules,
same channel with A+B ordering, minus engine 1's base-list keys).

    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_pcdeep.py pop|fp
        pop = production PubChem score (z(f.z) + 0.15 popularity, popularity union 200)
        fp  = popularity off (CASMI_POP_LAM = 0, CASMI_POP_UNION = 0): fingerprint evidence only

Kept cells of c053-c027, byte-identical except the PubChem cell (child-054 patch): setup, SMOKE switch, PubChem cell.
Dropped: engines 1 and 2, ICEBERG / GLACIER, merge, fusion, overlays. CPU kernel (no GPU quota); Rafi account (the
checkpoint is the output of rafiurrahman01/enveda-exp002-dfp-v2-r2b). A probe is never a final pick.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
VAR = sys.argv[1] if len(sys.argv) > 1 else "pop"
assert VAR in ("pop", "fp")
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
SRC = next(SRC_DIR.glob("*.ipynb"))
_s = importlib.util.spec_from_file_location("c054b", ROOT / "EXP/EXP002/children/child-054/build.py")
C54 = importlib.util.module_from_spec(_s); _s.loader.exec_module(C54)
CKPT, KSRC = "dfp_v2_r2b_s18000.pt", "rafiurrahman01/enveda-exp002-dfp-v2-r2b"
KEEP = ("'''CASMI26 v4n = v4i", "'''SMOKE switch:")
FPONLY = ("# ---- pcdeep-fp probe: popularity prior OFF in the PubChem channel (fingerprint evidence only)\n"
          "os.environ['CASMI_POP_LAM'] = '0'; os.environ['CASMI_POP_UNION'] = '0'\n"
          "print('pcdeep-fp: CASMI_POP_LAM', os.environ['CASMI_POP_LAM'], 'CASMI_POP_UNION', os.environ['CASMI_POP_UNION'], flush=True)\n")
PROBE = '''# ---- LEAN PROBE pcdeep-__VAR__: the PubChem-only list alone (A+B+r2b ordering). NOT a submission candidate.
_lss = pd.read_csv(os.path.join(COMP, 'sample_submission.csv'), dtype=str, keep_default_na=False)
_lrows, _ln = [], 0
for _lm in _lss.molecule_id:
    _v = PC.get(_lm) or PC.get(str(_lm)) or {}
    _seen, _out = set(), []                      # pc / pc_keys are already unique by score key (probe_one)
    for _x, _k in zip(_v.get('pc') or [], _v.get('pc_keys') or []):
        if _x and ';' not in _x and _k not in _seen:
            _seen.add(_k); _out.append(_x)
        if len(_out) == 25:
            break
    _ln += int(bool(_out))
    _lrows.append((_lm, ';'.join(_out) if _out else 'CCO'))
_lr = pd.DataFrame(_lrows, columns=['molecule_id', 'smiles'])
assert _lr.molecule_id.is_unique and _lr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25).all()
_lr.to_csv('submission.csv', index=False)
print('LEAN_PROBE_APPLIED', json.dumps(dict(cfg='pcdeep-__VAR__', molecules=len(_lr), with_pubchem=_ln)), flush=True)
'''

src = lambda c: "".join(c["source"])
nb = json.loads(SRC.read_text(encoding="utf-8"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
kept = [dict(c, outputs=[], execution_count=None) for c in code if any(src(c).startswith(k) for k in KEEP)]
pcc = [dict(c, outputs=[], execution_count=None) for c in code if "RUNNER = " in src(c) and "V17_PATCH" in src(c)]
assert len(kept) == 2 and len(pcc) == 1
pcc[0]["source"] = C54.patch_cell(src(pcc[0]), CKPT, "exact").splitlines(keepends=True)
assert "child-054 DreamsFP-v2" in src(pcc[0])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
cells = [dict(cell_type="markdown", metadata={}, source=[
    f"**LEAN PROBE pcdeep-{VAR}** (CPU): the PubChem-only list alone, ordered by FPNet A + B + our DreamsFP-v2 r2b"
    + (" with the popularity prior off" if VAR == "fp" else "") + ". Not a submission candidate. Built from c053-c027 by "
    "EXP/EXP002/children/probes/build_pcdeep.py."])] + kept
if VAR == "fp":
    cells.append(mk(FPONLY))
cells += pcc + [mk(PROBE.replace("__VAR__", VAR))]
for c in cells:
    if c["cell_type"] == "code":
        compile("".join(l for l in src(c).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
lean = dict(nb, cells=cells)
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
slug = f"enveda-exp002-probe-lean-pcdeep-{VAR}"
meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
meta.pop("machine_shape", None)
meta["dataset_sources"] = list(dict.fromkeys(list(meta["dataset_sources"]) + [C54.TC_DATASET]))
meta["kernel_sources"] = sorted(set(list(meta.get("kernel_sources") or []) + [KSRC]))
out = ROOT / "EXP/EXP002/kernels" / f"probe_lean_pcdeep_{VAR}"
out.mkdir(parents=True, exist_ok=True)
(out / f"{slug}.ipynb").write_text(json.dumps(lean, indent=1, ensure_ascii=False), encoding="utf-8")
(out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
print("built", out.relative_to(ROOT), "cells", len(cells))
