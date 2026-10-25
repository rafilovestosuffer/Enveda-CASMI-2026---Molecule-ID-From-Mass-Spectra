"""child-079 (D-2026-10-26-01; prepared before F1UD / G1UD read): child-064b r3 (public 0.465) + engine 1's generated top-1
for the UNGATED molecules where it differs from the final top-1 (= the subset U of probes F1UD / G1UD, D-2026-10-24-23):
RAW_TOP1 >= 1.5 OR library match >= 0.8, engine 1's raw top-1 generated (pid < 0, ranker order), score-key InChIKey14
different from the final top-1. D-2026-10-24-23's reading picks the variant: g >= f + 1 -> lock (generated top-1 at rank 1,
the fused top-1 at rank 2); f < g < f + 1 -> rank 2; g <= f -> neither. Child-077's placement function (moved, never
duplicated). Runs after child-064b's class-3 insert (which only touches gated molecules). Rafi account (child-064b's
swaplib / r2b sources).
    .venv/Scripts/python.exe EXP/EXP002/children/child-079/build.py
Output: EXP/EXP002/kernels/c079_c064b_genu_lock/, EXP/EXP002/kernels/c079_c064b_genu_r2/.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c064b_r3"
_s = importlib.util.spec_from_file_location("bgt", ROOT / "EXP/EXP002/children/probes/build_gated_top1.py")
BGT = importlib.util.module_from_spec(_s); _s.loader.exec_module(BGT)
L59 = BGT.L59
CELL = '''# ---- child-079 (D-2026-10-26-01): engine 1's generated top-1 at rank __RANK__ for UNGATED molecules where it differs from the
# final top-1 (subset U of probes F1UD / G1UD). After child-064b's class-3 insert.
C79_RANK, C79_TOP_TH, C79_LIB_TH = __RANK__, 1.5, 0.8
_c79_strict = not bool(globals().get('IS_RERUN', True))
_c79b = None


def _c79_place(toks, gen, rank):
    """Put gen at 1-based rank in toks (moved, not duplicated, if its metric identity is already listed); 25 at most."""
    gk = metric_identity(gen)
    if gk is None:
        return toks, False
    rest = [t for t in toks if metric_identity(t) != gk]
    return (rest[:rank - 1] + [gen] + rest[rank - 1:])[:25], True


try:
    _c79b = open('submission.csv', 'rb').read()
    _c79s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _c79rows, _c79u, _c79p = [], 0, 0
    for _cm, _cv in zip(_c79s.molecule_id, _c79s.smiles):
        _ct = _cv.split(';')
        _raw = RAW_TOP1.get(str(_cm)); _bv = BASE.get(_cm) or BASE.get(str(_cm))
        _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
        _gt = GEN_TOP1.get(str(_cm)); _ft = _ct[0] if _ct else None
        if _raw is not None and _lm is not None and not (_raw < C79_TOP_TH and _lm < C79_LIB_TH) and _gt and _ft:
            _kg, _kf = chem.score_key(_gt), chem.score_key(_ft)
            if _kg is not None and _kf is not None and _kg[:14] != _kf[:14]:
                _c79u += 1
                _ct, _ok = _c79_place(_ct, _gt, C79_RANK)
                _c79p += int(_ok)
        _c79rows.append((_cm, ';'.join(_ct)))
    _c79r = pd.DataFrame(_c79rows, columns=['molecule_id', 'smiles'])
    assert list(_c79r.molecule_id) == list(_c79s.molecule_id) and _c79r.molecule_id.is_unique
    assert _c79r.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _c79r.to_csv('submission.csv', index=False)
    print('C79_GENU_APPLIED', json.dumps(dict(rank=C79_RANK, subset=_c79u, placed=_c79p, molecules=len(_c79r))), flush=True)
except Exception as _c79x:
    if _c79_strict:
        raise
    if _c79b is not None:
        open('submission.csv', 'wb').write(_c79b)
    print('C79_GENU_FAILED -> child-064b file kept:', repr(_c79x), flush=True)
'''
VARIANTS = {"lock": 1, "r2": 2}
MSG = {"lock": "exp002 child-079L = child-064b r3 (public 0.465) + engine 1's generated top-1 locked at rank 1 for ungated molecules where it differs from the final top-1; D-2026-10-26-01 / D-2026-10-24-23 (G1UD >= F1UD + 1)",
       "r2": "exp002 child-079I = child-064b r3 (public 0.465) + engine 1's generated top-1 at rank 2 for ungated molecules where it differs from the final top-1; D-2026-10-26-01 / D-2026-10-24-23 (F1UD < G1UD < F1UD + 1)"}
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build(var):
    nb = json.loads(next(SRC_DIR.glob("*.ipynb")).read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    c3 = [i for i in code if src(nb["cells"][i]).startswith("# ---- child-063")]
    assert len(base) == 1 and len(c3) == 1 and base[0] < c3[0]
    bs = src(nb["cells"][base[0]])
    raw = "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-063\n"
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(raw) == 1 and "pids_.append(int(C.pid[i]))" in bs and "GEN_TOP1" not in bs
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "GEN_TOP1 = {}   # child-079 (= probes F1UD / G1UD): engine 1's top-1 when it is generated (pid < 0)\n")
    bs = bs.replace(raw, raw + "    GEN_TOP1[str(mid)] = smis[0] if (pids_ and pids_[0] < 0) else None   # child-079\n")
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(c3[0] + 1, mk(CELL.replace("__RANK__", str(VARIANTS[var]))))
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-c079-c064b-genu-{var}"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    out = ROOT / f"EXP/EXP002/kernels/c079_c064b_genu_{var}"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    (out / "message.txt").write_text(MSG[var], encoding="utf-8")
    print("built", out.relative_to(ROOT), m["id"])


if __name__ == "__main__":
    for v in VARIANTS:
        build(v)
