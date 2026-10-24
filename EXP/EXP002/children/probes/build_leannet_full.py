"""Full-size code-path test of lean-NET (D-2026-10-24-07). Never queued, never submitted.

The lean-NET commit run scores only SMOKE_N = 12 molecules, all confident, so NET_CORE logged edges = 0 and its edge /
derive / r2b-ranking path never ran on Kaggle. This copy of the built probe forces IS_RERUN = True (whole visible test,
400 molecules) and adds one diagnostic cell after the NET cell that writes net_diag.json (per molecule: raw top-1 score,
library match, parent flag, base-list top-1 key, edges, GEN_NET keys, and every key derived from the edge parents before
the new-key filter), so the run can be scored offline against the recovered dummy truths (tmp/dummy_truth.parquet).
NET_CORE itself is byte-identical to the probe.

    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_leannet_full.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/probe_lean_net"
OLD_RERUN = "IS_RERUN = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or _sig != '654e030e4173780e945252b4a5adf70b'"
NEW_RERUN = "IS_RERUN = True  # t-leannet-full (D-2026-10-24-07): whole visible test; never submitted"
T0 = "_T_NET0 = time.time()   # t-leannet-full: NET cell wall time\n"
DIAG = r'''# ---- t-leannet-full diagnostic (D-2026-10-24-07, never submitted): per-molecule NET record for offline scoring
print('T_LEANNET_NET_SECONDS', round(time.time() - _T_NET0, 1), flush=True)
_T_D0 = time.time(); _diag = {}
for _i, _edges in NET_EDGES.items():
    _bv = BASE.get(_i) or BASE.get(str(_i))
    _rec = dict(edges=_edges, raw=RAW_TOP1.get(str(_i)), lib=float(_bv[2]) if (_bv and len(_bv) > 2) else None,
                top1=chem.score_key(_bv[0][0]) if (_bv and _bv[0]) else None, parent=_i in _NP,
                net=[chem.score_key(_s) for _s in GEN_NET.get(_i, [])], derived_all=[])
    if _edges:
        _ti = _NM[_i]['target']; _tol = max(E.cfg.gen_tol_da, _ti * E.cfg.ppm_win * 1e-6); _all = set()
        for _j, _s in _edges:
            try:
                _prods = _ND.derive(_NP[_j][0], _ti - _NP[_j][1], tol=_tol, max_steps=2, max_per_analog=300)
            except Exception:
                _prods = []
            for _s2 in _prods:
                _std = chem.standardize_smiles(_s2)
                _k = chem.score_key(_std) if _std is not None else None
                if _k:
                    _all.add(_k)
        _rec['derived_all'] = sorted(_all)
    _diag[str(_i)] = _rec
json.dump(_diag, open('/kaggle/working/net_diag.json', 'w'))
print('T_LEANNET_DIAG', json.dumps(dict(molecules=len(_diag), with_edges=sum(bool(v['edges']) for v in _diag.values()),
                                        with_net=sum(bool(v['net']) for v in _diag.values()),
                                        seconds=round(time.time() - _T_D0, 1))), flush=True)
'''
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
src = lambda c: "".join(c["source"])


def build():
    nb = json.loads(next(SRC.glob("*.ipynb")).read_text(encoding="utf-8"))
    cells = nb["cells"]
    sw = [c for c in cells if OLD_RERUN in src(c)]
    assert len(sw) == 1
    sw[0]["source"] = src(sw[0]).replace(OLD_RERUN, NEW_RERUN).splitlines(keepends=True)
    ni = [i for i, c in enumerate(cells) if "# ---- lean-NET core (D-2026-10-23-12)" in src(c)]
    assert len(ni) == 1 and "LEAN PROBE lean-NET" in src(cells[ni[0] + 1])
    cells = cells[:ni[0]] + [mk(T0)] + [cells[ni[0]], mk(DIAG)] + cells[ni[0] + 1:]
    cells[0] = dict(cells[0], source=("> **t-leannet-full (D-2026-10-24-07), never submitted:** lean-NET on the whole "
                                      "visible test + net_diag.json.\n\n" + src(cells[0])).splitlines(keepends=True))
    for c in cells:
        if c["cell_type"] == "code":
            compile("".join(l for l in src(c).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-t-leannet-full"
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
    out = ROOT / "tmp/t_leannet_full"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(dict(nb, cells=cells), indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "cells", len(cells))


if __name__ == "__main__":
    build()
