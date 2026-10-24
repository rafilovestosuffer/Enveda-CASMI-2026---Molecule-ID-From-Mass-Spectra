"""k4 full-size test of child-075 (D-2026-10-24-16). Never queued, never submitted (k4 = shahedtheboss).

Copy of the built child-075 with IS_RERUN forced (whole visible test), D2 in place of r2b as child-066's SWAP ranker (as
k4_timing's t-c066), and the routing gate opened (R75_TOP_TH = R75_LIB_TH = 1e9): every molecule gets engine 1's own list
first, so on the recovered dummy truths (expA159) the run measures engine 1's list against the fused list on 400 library
molecules (the class-1 cost side of routing) and exercises the cell at full size.
    .venv/Scripts/python.exe EXP/EXP002/children/child-075/build_k4_full.py
Output: tmp/k4_t_c075_d2_full/.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_s = importlib.util.spec_from_file_location("k4t", ROOT / "EXP/EXP002/children/k4_timing/build.py")
KT = importlib.util.module_from_spec(_s); _s.loader.exec_module(KT)
SRC = ROOT / "EXP/EXP002/kernels/c075_c066_route_r1"
OLD_GATE = "R75_TOP_TH, R75_LIB_TH = 1.5, 0.8"
NEW_GATE = "R75_TOP_TH, R75_LIB_TH = 1e9, 1e9   # k4 t-c075: route every molecule (code path + engine-1-vs-fused on the dummy)"
src = lambda c: "".join(c["source"])


def build():
    nb = json.loads(next(SRC.glob("*.ipynb")).read_text(encoding="utf-8"))
    cells = nb["cells"]
    for old, new in ((KT.OLD_RERUN, KT.NEW_RERUN), (OLD_GATE, NEW_GATE)):
        hit = [c for c in cells if old in src(c)]
        assert len(hit) == 1, old
        hit[0]["source"] = src(hit[0]).replace(old, new).splitlines(keepends=True)
    sw = [c for c in cells if "print('child-066 SWAP ranker r2b:'" in src(c)]
    assert len(sw) == 1
    s = src(sw[0]); a = s.index('# child-054: DreamsFP-v2'); b = s.index("print('child-066 SWAP ranker r2b:'"); e = s.index('\n', b) + 1
    assert s.count('dfp_v2_r2b_s18000') == 2
    sw[0]["source"] = (s[:a] + KT.D2_BLOCK + s[e:]).splitlines(keepends=True)
    assert 'r2b_s18000' not in json.dumps(nb)
    md = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"][0]
    cells[md]["source"] = ("> **k4 t-c075 full-size test (D-2026-10-24-16), never submitted:** D2 for r2b, every molecule routed, "
                           "whole visible test.\n\n" + src(cells[md])).splitlines(keepends=True)
    for c in cells:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-t-c075-d2-full-k4"
    ds = [d for d in meta["dataset_sources"] if d != "rafiurrahman01/enveda-swaplib"]
    meta.update(id=f"shahedtheboss/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", kernel_sources=[],
                dataset_sources=list(dict.fromkeys(ds + ["ahmedberatozer/casmi26-dreamsfp-d2", "shahedtheboss/enveda-swaplib"])))
    out = ROOT / "tmp/k4_t_c075_d2_full"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "| cells", len(cells), "| datasets", meta["dataset_sources"][-3:])


if __name__ == "__main__":
    build()
