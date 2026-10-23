"""child-070 = child-060b + test-set networking insert (D-2026-10-24-03).

Cells added to child-060b (every existing cell byte-identical except child-059's RAW_TOP1 edit of the base-list cell):
  (1) right after the base-list cell, before the ICE cell rewrites BASE as a 3-tuple: child-054's r2b loader (bank _RB)
      + lean-NET's NET_CORE (v2, EXP/EXP002/children/probes/build_leannet.py) with a 2-hour time budget on its target
      loop -> GEN_NET[molecule] = network-derived candidates (new keys only), r2b order;
  (2) right after the v18 receipt cell (V43_DATASET_SOURCES, child-063's position): the top GEN_NET candidate goes to
      final rank C70_RANK = 2 for molecules the class-3 gate flags (RAW_TOP1 < 1.5 AND library match < 0.8).
Rafi account (r2b is a Rafi kernel output).
    .venv/Scripts/python.exe EXP/EXP002/children/child-070/build.py
Output: EXP/EXP002/kernels/c070_c060b_net_r2/.
"""
from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c060b_gluzdov_v18"
_s = importlib.util.spec_from_file_location("bln70", ROOT / "EXP/EXP002/children/probes/build_leannet.py")
BLN = importlib.util.module_from_spec(_s); _s.loader.exec_module(BLN)
L59 = BLN.L59
RECEIPT_MARK = "V43_DATASET_SOURCES = "
LOOP = "for _i, _di in _NM.items():\n"
assert BLN.NET_CORE.count(LOOP) == 1 and "_net_rule(_ti - _PT, _tol)" in BLN.NET_CORE
NET = BLN.NET_CORE.replace(LOOP, "_net_t0 = time.time(); NET_BUDGET_S = 7200   # child-070: 2-hour budget\n" + LOOP +
                           "    if time.time() - _net_t0 > NET_BUDGET_S:\n"
                           "        NET_STATS['budget_hit'] = 1\n"
                           "        break\n")
FINAL = '''# ---- child-070 (D-2026-10-24-03): top test-set-network candidate at final rank 2 for class-3-gated molecules
C70_RANK, C70_TOP_TH, C70_LIB_TH = 2, 1.5, 0.8
_c70_strict = not bool(globals().get('IS_RERUN', True))
_c70b = None
try:
    _c70b = open('submission.csv', 'rb').read()
    _c70s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _c70rows, _c70g, _c70i = [], 0, 0
    for _cm, _cv in zip(_c70s.molecule_id, _c70s.smiles):
        _ct = _cv.split(';')
        _raw = RAW_TOP1.get(str(_cm))
        _bv = BASE.get(_cm) or BASE.get(str(_cm))
        _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
        if _raw is not None and _lm is not None and _raw < C70_TOP_TH and _lm < C70_LIB_TH:
            _c70g += 1
            _have = {metric_identity(x) for x in _ct}
            for _s in GEN_NET.get(str(_cm), []):
                _mk = metric_identity(_s)
                if _mk is not None and _mk not in _have:
                    _ct = (_ct[:C70_RANK - 1] + [_s] + _ct[C70_RANK - 1:])[:25]
                    _c70i += 1
                    break
        _c70rows.append((_cm, ';'.join(_ct)))
    _c70r = pd.DataFrame(_c70rows, columns=['molecule_id', 'smiles'])
    assert list(_c70r.molecule_id) == list(_c70s.molecule_id) and _c70r.molecule_id.is_unique
    assert _c70r.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _c70r.to_csv('submission.csv', index=False)
    print('C070_INSERT', json.dumps(dict(gated=_c70g, inserted=_c70i, molecules=len(_c70r), net_molecules=len(GEN_NET))), flush=True)
except Exception as _c70x:
    if _c70_strict:
        raise
    if _c70b is not None:
        open('submission.csv', 'wb').write(_c70b)
    print('C070_INSERT_FAILED -> list kept:', repr(_c70x), flush=True)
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
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n" + L59["POOLPOP"])
    nb["cells"][base[0]]["source"] = bs.splitlines(keepends=True)
    nb["cells"].insert(rec[0] + 1, mk(FINAL))                      # from the back so indices stay valid
    nb["cells"].insert(base[0] + 1, mk(BLN.LOADER + NET))
    md = [i for i, c in enumerate(nb["cells"]) if c["cell_type"] == "markdown"][0]
    nb["cells"][md]["source"] = ("> **child-070:** child-060b + test-set molecular networking: candidates derived from confident "
                                 "test-set neighbours (engine 1's rules), r2b order; the top one at final rank 2 for class-3-gated "
                                 "molecules; D-2026-10-24-03.\n\n" + src(nb["cells"][md])).splitlines(keepends=True)
    old = [src(c) for c in before["cells"]]
    assert len(nb["cells"]) == len(before["cells"]) + 2
    assert sum(1 for c in nb["cells"] if src(c) in old) == len(before["cells"]) - 2   # markdown + base-list cell changed
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-c070-c060b-net-r2"
    m = dict(meta, id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
             dataset_sources=list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-training-code"])),
             kernel_sources=list(dict.fromkeys([k for k in (meta.get("kernel_sources") or []) if not k.startswith("rhrhrhrhrh/")]
                                               + ["rafiurrahman01/enveda-exp002-dfp-v2-r2b"])))
    out = ROOT / "EXP/EXP002/kernels/c070_c060b_net_r2"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), slug, "| cells", len(nb["cells"]), "| kernel_sources", m["kernel_sources"])


if __name__ == "__main__":
    build()
