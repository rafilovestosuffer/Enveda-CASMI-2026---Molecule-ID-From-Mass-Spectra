"""k4 full-size code-path test of child-070 (D-2026-10-24-07). Never queued, never submitted (k4 = shahedtheboss).

The child-070 commit smoke scores only SMOKE_N = 12 confident molecules, so neither NET_CORE's edge / derive / ranking
path nor the C070 insert runs on Kaggle before the hidden test. This copy of the built child-070:
  * forces IS_RERUN = True (whole visible test at the rerun budgets, as the k4 timing runs, D-2026-10-23-03);
  * uses DreamsFP D2 in place of r2b as the NET ranker (same architecture; r2b is a private Rafi kernel output);
  * opens the class-3 gate for every molecule (C70_TOP_TH = C70_LIB_TH = 1e9), so every molecule with a network
    candidate gets the rank-2 insert (code path + the class-1 cost of an always-open gate on the dummy truths);
  * adds one cell after the NET cell that prints the NET wall time and writes net_c070.json (edges, GEN_NET keys).
    .venv/Scripts/python.exe EXP/EXP002/children/child-070/build_k4_full.py
Output: tmp/k4_t_c070_d2_full/.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/c070_c060b_net_r2"
OLD_RERUN = "IS_RERUN = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or _sig != '654e030e4173780e945252b4a5adf70b'"
NEW_RERUN = "IS_RERUN = True  # k4 t-c070 FULL-SIZE TEST (D-2026-10-24-07): whole visible test; never submitted"
OLD_GATE = "C70_RANK, C70_TOP_TH, C70_LIB_TH = 2, 1.5, 0.8"
NEW_GATE = "C70_RANK, C70_TOP_TH, C70_LIB_TH = 2, 1e9, 1e9   # k4 t-c070: gate open for every molecule (code-path test)"
D2_BLOCK = ("_swd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))\n"
            "assert _swd2, 'dreamsfp_d2.pt not attached'\n"
            "sys.path.insert(0, os.path.dirname(_swd2[0]))\n"
            "import dreams_model as _swdm\n"
            "_swdm.patch_fpnet_load_model()\n"
            "_RB = fpnet.ModelBank([_swd2[0]], device=dev)\n"
            "print('t-c070 NET ranker D2 (k4 stand-in for r2b):', _swd2[0], flush=True)\n")
DIAG = r'''# ---- k4 t-c070 diagnostic (D-2026-10-24-07, never submitted)
print('T_C070_NET_SECONDS', round(time.time() - _net_t0, 1), json.dumps(NET_STATS), flush=True)
json.dump(dict(edges={str(k): v for k, v in NET_EDGES.items()},
               net={str(k): [chem.score_key(s) for s in v] for k, v in GEN_NET.items()},
               raw={str(k): v for k, v in RAW_TOP1.items()}), open('/kaggle/working/net_c070.json', 'w'))
'''
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
src = lambda c: "".join(c["source"])


def build():
    nb = json.loads(next(SRC.glob("*.ipynb")).read_text(encoding="utf-8"))
    cells = nb["cells"]
    sw = [c for c in cells if OLD_RERUN in src(c)]
    assert len(sw) == 1
    sw[0]["source"] = src(sw[0]).replace(OLD_RERUN, NEW_RERUN).splitlines(keepends=True)
    gt = [c for c in cells if OLD_GATE in src(c)]
    assert len(gt) == 1
    gt[0]["source"] = src(gt[0]).replace(OLD_GATE, NEW_GATE).splitlines(keepends=True)
    ni = [i for i, c in enumerate(cells) if "# ---- lean-NET core (D-2026-10-23-12)" in src(c)]
    assert len(ni) == 1
    s = src(cells[ni[0]])
    a = s.index("# child-054: DreamsFP-v2"); b = s.index("print('lean-NET r2b ranker:'"); e = s.index("\n", b) + 1
    assert s.count("dfp_v2_r2b_s18000") == 2 and a < b < s.index("# ---- lean-NET core")
    cells[ni[0]]["source"] = (s[:a] + D2_BLOCK + s[e:]).splitlines(keepends=True)
    cells.insert(ni[0] + 1, mk(DIAG))
    assert "r2b_s18000" not in json.dumps(nb)
    md = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"][0]
    cells[md]["source"] = ("> **k4 t-c070 full-size test (D-2026-10-24-07), never submitted:** child-070 with D2 as the NET "
                           "ranker, gate open for every molecule, whole visible test.\n\n" + src(cells[md])).splitlines(keepends=True)
    for c in cells:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = "enveda-exp002-t-c070-d2-full-k4"
    meta.update(id=f"shahedtheboss/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
                kernel_sources=[k for k in meta.get("kernel_sources") or [] if not k.startswith("rafiurrahman01/")],
                dataset_sources=list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-dreamsfp-d2"])))
    out = ROOT / "tmp/k4_t_c070_d2_full"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "| cells", len(cells), "| kernel_sources", meta["kernel_sources"])


if __name__ == "__main__":
    build()
