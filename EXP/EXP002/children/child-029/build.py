"""child-029 / child-030 = parent + protection of engine 1's generated top-1 (the class-3 route, expA76).

    .venv/Scripts/python.exe EXP/EXP002/children/child-029/build.py r2   [c028|c027]   -> child-029 (rank-2 insert)
    .venv/Scripts/python.exe EXP/EXP002/children/child-029/build.py lock [c028|c027]   -> child-030 (rank-1 lock)

Changes vs the parent (asserted; every other cell byte-identical):
  (1) base-list cell: one line after BASE_TAIL_CANDIDATES records GEN_TOP = {molecule: base top-1} for molecules whose
      engine-1 base top-1 (post-popularity, pre-merge) is a generated derivative ('|gen' form);
  (2) one final cell after the E2R2 cell: when the pre-fusion top-1 is that generated candidate (no PubChem promotion
      displaced it), it is moved to final rank 2 (r2) or rank 1 (lock); its other occurrences are dropped, the rest
      keeps order, lists are cut to 25 and checked. Exactly harness/gen_study.py GEN_BLOCK. Commit run: fail loudly;
      scoring rerun: on any error the E2R2 file is kept.
expA76 (pre-registered): r2 is a candidate (class-3 sim +0.024 [+0.015,+0.034], NPX dbdrop +0.010, class-1 panels
>= -0.0007); lock is NOT (fold0_np lib -0.013) but has the large class-3 upside (+0.094), so child-030 exists only as a
labelled calibration probe of the hidden class-3 / absent share and as a diverse final-pick candidate.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MODE = sys.argv[1] if len(sys.argv) > 1 else "r2"
PARENT = sys.argv[2] if len(sys.argv) > 2 else "c028"
assert MODE in ("r2", "lock") and PARENT in ("c028", "c027"), (MODE, PARENT)
SRCS = {"c028": ROOT / "EXP/EXP002/kernels/c028_c027_e1all_lock/enveda-exp002-c028-c027-e1alllock.ipynb",
        "c027": ROOT / "EXP/EXP002/kernels/c027_c026_fraggap/enveda-exp002-c027-c026-fraggap.ipynb"}
SRC = SRCS[PARENT]
NUM = "029" if MODE == "r2" else "030"
SLUG = f"enveda-exp002-c{NUM}-{PARENT}-gen{MODE}"
DST_DIR = ROOT / f"EXP/EXP002/kernels/c{NUM}_{PARENT}_gen{MODE}"
DST = DST_DIR / f"{SLUG}.ipynb"
TAIL = "BASE_TAIL_CANDIDATES = {str(k): list(v[0]) for k, v in BASE.items()}"
GEN_LINE = ("\n# child-029/030 (expA76): engine 1's generated base top-1 per molecule, recorded before the stage cell "
            "overwrites BASE\nGEN_TOP = {str(m): v[0][0] for m, v in BASE.items() if v[0] and len(v) > 4 and v[4] "
            "and str(v[4][0]).endswith('|gen')}\nprint('generated base top-1 molecules', len(GEN_TOP), flush=True)\n")
GEN_CELL = '''# ---- child-{num} (expA76): engine 1's generated top-1 -> final rank {rank} (class-3 route). Final cell, after E2R2.
GEN_MODE = {mode!r}
_GEN_STRICT = not bool(globals().get('IS_RERUN', True))
_gb = None
try:
    _gb = open('submission.csv', 'rb').read()
    _gs = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _grows, _gn, _gch = [], 0, 0
    for _gm, _gv in zip(_gs.molecule_id, _gs.smiles):
        _gt = _gv.split(';')
        _g = GEN_TOP.get(str(_gm))
        if _g and (PREFUSION_LISTS.get(str(_gm)) or [None])[0] == _g:
            _gk = metric_identity(_g)
            _rest = [t for t in _gt if metric_identity(t) != _gk]
            if GEN_MODE == 'lock' or (_gt and metric_identity(_gt[0]) != _gk):
                _new = ([_g] + _rest)[:25] if GEN_MODE == 'lock' else (_rest[:1] + [_g] + _rest[1:])[:25]
                _gch += int(_new != _gt)
                _gt = _new
            _gn += 1
        _grows.append((_gm, ';'.join(_gt)))
    _gr = pd.DataFrame(_grows, columns=['molecule_id', 'smiles'])
    assert list(_gr.molecule_id) == list(_gs.molecule_id) and _gr.molecule_id.is_unique
    assert _gr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _gr.to_csv('submission.csv', index=False)
    print('GEN_APPLIED', json.dumps(dict(mode=GEN_MODE, eligible=_gn, changed=_gch, generated_top1=len(GEN_TOP))), flush=True)
except Exception as _gex:
    if _GEN_STRICT:
        raise
    if _gb is not None:
        open('submission.csv', 'wb').write(_gb)
    print('GEN_FAILED -> E2R2 file kept:', repr(_gex), flush=True)
'''

src = lambda c: "".join(c["source"])
nb = json.loads(SRC.read_text(encoding="utf-8"))
before = json.loads(SRC.read_text(encoding="utf-8"))
code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
base_i = [i for i in code if TAIL in src(nb["cells"][i])]
assert len(base_i) == 1 and src(nb["cells"][base_i[0]]).count(TAIL) == 1
nb["cells"][base_i[0]]["source"] = src(nb["cells"][base_i[0]]).replace(TAIL, TAIL + GEN_LINE).splitlines(keepends=True)
last = code[-1]
assert "e2r2" in src(nb["cells"][last]).lower(), "parent's last code cell must be the E2R2 cell"
nb["cells"].append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None,
                        source=GEN_CELL.format(num=NUM, rank=2 if MODE == "r2" else 1, mode=MODE).splitlines(keepends=True)))
nb["cells"][0]["source"] = (f"child-{NUM}: {PARENT} + engine 1's generated top-1 at final rank {2 if MODE == 'r2' else 1} "
                            f"(expA76). Everything else is {PARENT}.\n\n" + src(nb["cells"][0])).splitlines(keepends=True)
changed = [k for k, (a, b) in enumerate(zip(before["cells"], nb["cells"])) if a["source"] != b["source"]]
assert len(nb["cells"]) == len(before["cells"]) + 1 and changed == [0, base_i[0]], changed
meta = json.loads((SRC.parent / "kernel-metadata.json").read_text())
meta.update(id=f"rafiurrahman01/{SLUG}", title=SLUG.replace("-", " "), code_file=DST.name)
DST_DIR.mkdir(parents=True, exist_ok=True)
DST.write_text(json.dumps(nb, indent=1), encoding="utf-8")
(DST_DIR / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
for c in nb["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in c["source"] if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
print(f"child-{NUM} built ({MODE}, parent {PARENT}) ->", DST.relative_to(ROOT), "| changed", changed, "+ final GEN cell")
