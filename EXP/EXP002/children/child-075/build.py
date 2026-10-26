"""child-075 = child-066 + class-3 routing: molecules the class-3 gate flags get engine 1's own list (D-2026-10-24-16).

Evidence: in the fused final list class 3 contributes <= ~2 of ~58 public molecule-equivalents (D-2026-10-20-11), while engine
1's generated candidates alone (lean-DSWAP, config D + SWAP) hold 5.3 on the real test; the v19 fusion (weighted reciprocal
rank, both engines) buries a candidate that only engine 1 holds. On engine 1's own OOF lists (expA167) the generated /
database balance is already near-optimal, so the list engine 1 itself produces is the natural one for likely-novel molecules.

Cells added to child-066 (every existing cell byte-identical except child-059's RAW_TOP1 edit of the base-list cell):
  right after the v18 receipt cell: for each molecule with RAW_TOP1 < 1.5 AND library match < 0.8 (child-059's gate), the
  final list = engine 1's ICE / GLACIER-reranked top 25 (BASE after the ICE cell, SWAP products included) followed by the
  fused list's remaining candidates, deduplicated by metric_identity, truncated to 25. C075_ROUTE logs gated / routed / top-1
  changed. Ungated molecules keep the fused list.
    .venv/Scripts/python.exe EXP/EXP002/children/child-075/build.py
Output: EXP/EXP002/kernels/c075_c066_route_r1/.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c066_c060b_swap_r2b"

ON_C068 = "c068" in sys.argv[1:]   # D-2026-10-26-02: the same cells rebased on child-068 (after its reading)
if ON_C068:
    SRC_DIR = ROOT / "EXP/EXP002/kernels/c068_c060b_swapg_r2b"
_s = importlib.util.spec_from_file_location("bln75", ROOT / "EXP/EXP002/children/probes/build_leannet.py")
BLN = importlib.util.module_from_spec(_s); _s.loader.exec_module(BLN)
L59 = BLN.L59
RECEIPT_MARK = "V43_DATASET_SOURCES = "
FINAL = '''# ---- child-075 (D-2026-10-24-16): class-3 routing - gated molecules get engine 1's own (ICE / GLACIER-reranked) list
R75_TOP_TH, R75_LIB_TH = 1.5, 0.8
_r75_strict = not bool(globals().get('IS_RERUN', True))
_r75b = None
try:
    _r75b = open('submission.csv', 'rb').read()
    _r75s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _r75rows, _r75g, _r75r, _r75t1 = [], 0, 0, 0
    for _rm, _rv in zip(_r75s.molecule_id, _r75s.smiles):
        _ct = _rv.split(';')
        _raw = RAW_TOP1.get(str(_rm))
        _bv = BASE.get(_rm) or BASE.get(str(_rm))
        _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
        if _raw is not None and _lm is not None and _raw < R75_TOP_TH and _lm < R75_LIB_TH and _bv[0]:
            _r75g += 1
            _new, _have = [], set()
            for _s in list(_bv[0]) + _ct:
                _mk = metric_identity(_s)
                if _mk is None or _mk in _have:
                    continue
                _have.add(_mk); _new.append(_s)
                if len(_new) >= 25:
                    break
            if _new and _new != _ct:
                _r75r += 1; _r75t1 += int(_new[0] != _ct[0])
                _ct = _new
        _r75rows.append((_rm, ';'.join(_ct)))
    _r75r_ = pd.DataFrame(_r75rows, columns=['molecule_id', 'smiles'])
    assert list(_r75r_.molecule_id) == list(_r75s.molecule_id) and _r75r_.molecule_id.is_unique
    assert _r75r_.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _r75r_.to_csv('submission.csv', index=False)
    print('C075_ROUTE', json.dumps(dict(gated=_r75g, routed=_r75r, top1_changed=_r75t1, molecules=len(_r75r_))), flush=True)
except Exception as _r75x:
    if _r75_strict:
        raise
    if _r75b is not None:
        open('submission.csv', 'wb').write(_r75b)
    print('C075_ROUTE_FAILED -> list kept:', repr(_r75x), flush=True)
'''
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb_path = next(SRC_DIR.glob("*.ipynb"))
    before = json.loads(nb_path.read_text(encoding="utf-8"))
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    code = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "code"]
    base = [i for i in code if src(nb["cells"][i]).startswith(L59["BASE_MARK"])]
    rec = [i for i in code if src(nb["cells"][i]).startswith(RECEIPT_MARK)]
    assert len(base) == 1 and len(rec) == 1 and base[0] < rec[0], (base, rec)
    bs = src(nb["cells"][base[0]])
    assert "RAW_TOP1 = {}" not in bs and bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n" + L59["POOLPOP"])
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(rec[0] + 1, mk(FINAL))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = ("> **child-075:** child-066 + class-3 routing: molecules the class-3 gate flags get engine 1's own "
                                 "ICE / GLACIER-reranked list (SWAP products included) ahead of the fused list; D-2026-10-24-16.\n\n"
                                 + src(nb["cells"][md])).splitlines(keepends=True)
    old = [src(c) for c in before["cells"]]
    assert len(nb["cells"]) == len(before["cells"]) + 1
    assert sum(1 for c in nb["cells"] if src(c) in old) == len(before["cells"]) - 2   # markdown + base-list cell changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c075b-c068-route-r1" if ON_C068 else "enveda-exp002-c075-c066-route-r1"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb")
    out = ROOT / ("EXP/EXP002/kernels/c075b_c068_route_r1" if ON_C068 else "EXP/EXP002/kernels/c075_c066_route_r1")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells", len(nb["cells"]), "| kernel_sources", m.get("kernel_sources"))


if __name__ == "__main__":
    build()
