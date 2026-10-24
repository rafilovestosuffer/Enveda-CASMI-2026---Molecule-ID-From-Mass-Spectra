"""k4 full-size tests of child-073 / child-074 (D-2026-10-24-14). Never queued, never submitted (k4 = shahedtheboss).

    .venv/Scripts/python.exe EXP/EXP002/children/child-073/build_k4_full.py net     # t-c073
    .venv/Scripts/python.exe EXP/EXP002/children/child-073/build_k4_full.py netsw   # t-c074

Copies of the built stack with: IS_RERUN forced (whole visible test); DreamsFP D2 in place of r2b in BOTH loaders (child-064b's
SWAP ranker _SWB and the network ranker _RB; r2b is a private Rafi kernel output); every gate opened (child-070's insert,
child-064b's rank-3 insert and, for child-074, the SWAP-on-network block), so the two inserts interact on every molecule
and the wall time is an upper bound; plus child-070's k4 diagnostic cell (NET wall time, net_c070.json).
Output: tmp/k4_t_c073_d2_full/ or tmp/k4_t_c074_d2_full/.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
_s = importlib.util.spec_from_file_location("k470b", ROOT / "EXP/EXP002/children/child-070/build_k4_full.py")
K70 = importlib.util.module_from_spec(_s); _s.loader.exec_module(K70)
_s = importlib.util.spec_from_file_location("k471b", ROOT / "EXP/EXP002/children/child-071/build_k4_full.py")
K71 = importlib.util.module_from_spec(_s); _s.loader.exec_module(K71)
src = K70.src
OLD_C3 = "C3_RANK, C3_TOP_TH, C3_LIB_TH = 3, 1.5, 0.8"
NEW_C3 = "C3_RANK, C3_TOP_TH, C3_LIB_TH = 3, 1e9, 1e9   # k4 t-c073/074: child-064b's insert gate open (code-path test)"
SWB_D2 = ("_swd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))\n"
          "assert _swd2, 'dreamsfp_d2.pt not attached'\n"
          "sys.path.insert(0, os.path.dirname(_swd2[0]))\n"
          "import dreams_model as _swdm\n"
          "_swdm.patch_fpnet_load_model()\n"
          "_SWB = fpnet.ModelBank([_swd2[0]], device=dev)\n"
          "print('child-064 SWAP ranker D2 (k4 stand-in for r2b):', _swd2[0], flush=True)\n")


def build(variant):
    tag = "c073" if variant == "net" else "c074"
    SRC = ROOT / "EXP/EXP002/kernels" / ("c073_c064b_net_r2" if variant == "net" else "c074_c064b_netsw_r2")
    nb = json.loads(next(SRC.glob("*.ipynb")).read_text(encoding="utf-8"))
    cells = nb["cells"]
    reps = [(K70.OLD_RERUN, K70.NEW_RERUN), (K70.OLD_GATE, K70.NEW_GATE), (OLD_C3, NEW_C3)]
    if variant == "netsw":
        reps.append((K71.OLD_NSG, K71.NEW_NSG))
    for old, new in reps:
        hit = [c for c in cells if old in src(c)]
        assert len(hit) == 1, old
        hit[0]["source"] = src(hit[0]).replace(old, new).splitlines(keepends=True)
    # child-064b's SWAP cell: its r2b loader -> D2 (_SWB)
    sw = [c for c in cells if "print('child-064 SWAP ranker r2b:'" in src(c)]
    assert len(sw) == 1
    s = src(sw[0]); a = s.index("# child-064: SWAP products ranked by our DreamsFP-v2 r2b")
    b = s.index("print('child-064 SWAP ranker r2b:'"); e = s.index("\n", b) + 1
    sw[0]["source"] = (s[:a] + SWB_D2 + s[e:]).splitlines(keepends=True)
    # network cell: its r2b loader -> D2 (_RB), then child-070's k4 diagnostic cell
    ni = [i for i, c in enumerate(cells) if "# ---- lean-NET core (D-2026-10-23-12)" in src(c)]
    assert len(ni) == 1
    s = src(cells[ni[0]])
    a = s.index("# child-054: DreamsFP-v2"); b = s.index("print('lean-NET r2b ranker:'"); e = s.index("\n", b) + 1
    cells[ni[0]]["source"] = (s[:a] + K70.D2_BLOCK + s[e:]).splitlines(keepends=True)
    cells.insert(ni[0] + 1, K70.mk(K70.DIAG))
    assert "r2b_s18000" not in json.dumps(nb), "an r2b reference is left"
    md = [i for i, c in enumerate(cells) if c["cell_type"] == "markdown"][0]
    cells[md]["source"] = (f"> **k4 t-{tag} full-size test (D-2026-10-24-14), never submitted:** D2 for r2b in both loaders, every "
                           "gate open, whole visible test.\n\n" + src(cells[md])).splitlines(keepends=True)
    for c in cells:
        if c["cell_type"] == "code":
            compile("\n".join(l for l in src(c).splitlines() if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC / "kernel-metadata.json").read_text(encoding="utf-8"))
    slug = f"enveda-exp002-t-{tag}-d2-full-k4"
    ds = [d for d in meta["dataset_sources"] if not d.startswith("rafiurrahman01/")]
    meta.update(id=f"shahedtheboss/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb",
                kernel_sources=[k for k in meta.get("kernel_sources") or [] if not k.startswith("rafiurrahman01/")],
                dataset_sources=list(dict.fromkeys(ds + ["ahmedberatozer/casmi26-dreamsfp-d2", "shahedtheboss/enveda-swaplib"])))
    out = ROOT / f"tmp/k4_t_{tag}_d2_full"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "| cells", len(cells), "| datasets", meta["dataset_sources"][-3:], "| kernels", meta["kernel_sources"])


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "net")
