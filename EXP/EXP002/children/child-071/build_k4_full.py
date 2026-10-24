"""k4 full-size code-path test of child-071 (D-2026-10-24-08). Never queued, never submitted (k4 = shahedtheboss).

Same changes as child-070's k4 test (child-070/build_k4_full.py: IS_RERUN forced, D2 in place of r2b as the NET ranker,
child-070's insert gate open for every molecule, net_c070.json + NET wall time) plus child-071's SWAP-on-network gate
opened (NETSW_TOP_TH = NETSW_LIB_TH = 1e9) and k4's copy of swaplib (shahedtheboss/enveda-swaplib).
    .venv/Scripts/python.exe EXP/EXP002/children/child-071/build_k4_full.py
Output: tmp/k4_t_c071_d2_full/.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_s = importlib.util.spec_from_file_location("k470", ROOT / "EXP/EXP002/children/child-070/build_k4_full.py")
K70 = importlib.util.module_from_spec(_s); _s.loader.exec_module(K70)
SRC = ROOT / "EXP/EXP002/kernels/c071_c070_netswap_r2"
OLD_NSG = "NETSW_TOP_TH, NETSW_LIB_TH, NETSW_BUDGET_S, NETSW_MAX = 1.5, 0.8, 3600, 100"
NEW_NSG = ("NETSW_TOP_TH, NETSW_LIB_TH, NETSW_BUDGET_S, NETSW_MAX = 1e9, 1e9, 3600, 100   "
           "# k4 t-c071: SWAP-on-network gate open for every molecule (code-path test)")
src = K70.src


def build():
    nb = json.loads(next(SRC.glob("*.ipynb")).read_text(encoding="utf-8"))
    cells = nb["cells"]
    for old, new in ((K70.OLD_RERUN, K70.NEW_RERUN), (K70.OLD_GATE, K70.NEW_GATE), (OLD_NSG, NEW_NSG)):
        hit = [c for c in cells if old in src(c)]
        assert len(hit) == 1, old
        hit[0]["source"] = src(hit[0]).replace(old, new).splitlines(keepends=True)
    ni = [i for i, c in enumerate(cells) if "# ---- lean-NET core (D-2026-10-23-12)" in src(c)]
    assert len(ni) == 1
    s = src(cells[ni[0]])
    a = s.index("# child-054: DreamsFP-v2"); b = s.index("print('lean-NET r2b ranker:'"); e = s.index("\n", b) + 1
    assert s.count("dfp_v2_r2b_s18000") == 2 and a < b < s.index("# ---- lean-NET core")
    cells[ni[0]]["source"] = (s[:a] + K70.D2_BLOCK + s[e:]).splitlines(keepends=True)
    cells.insert(ni[0] + 1, K70.mk(K70.DIAG))
    assert "r2b_s18000" not in json.dumps(nb)
    md = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"][0]
    cells[md]["source"] = ("> **k4 t-c071 full-size test (D-2026-10-24-08), never submitted:** child-071 with D2 as the NET "
                           "ranker, both gates open for every molecule, whole visible test.\n\n" + src(cells[md])).splitlines(keepends=True)
    for c in cells:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-t-c071-d2-full-k4"
    ds = [d for d in meta["dataset_sources"] if d != "rafiurrahman01/enveda-swaplib"]
    meta.update(id=f"shahedtheboss/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
                kernel_sources=[k for k in meta.get("kernel_sources") or [] if not k.startswith("rafiurrahman01/")],
                dataset_sources=ds + ["ahmedberatozer/casmi26-dreamsfp-d2", "shahedtheboss/enveda-swaplib"])
    out = ROOT / "tmp/k4_t_c071_d2_full"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "| cells", len(cells), "| datasets", meta["dataset_sources"][-3:])


if __name__ == "__main__":
    build()
