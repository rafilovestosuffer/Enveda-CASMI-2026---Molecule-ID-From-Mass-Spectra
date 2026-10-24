"""Lean CPU probe lean-NETSW (D-2026-10-24-10; NOT a submission candidate): lean-NET's network-derived candidates plus
SWAP products of the same network parents (child-071's NETSW block), r2b order, submitted alone.

    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_leannetsw.py          # probe (Rafi CPU, commit smoke)
    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_leannetsw.py --full   # full-size test copy (never queued)

The built lean-NET probe (EXP/EXP002/kernels/probe_lean_net) with one change: child-071's NETSW block is appended to the
NET cell with its gate opened (NETSW_TOP_TH = NETSW_LIB_TH = 1e9), because a probe scores every molecule, not only the
class-3-gated ones child-071 inserts for. GEN_NET = top 25 of (rule-derived u SWAP) by r2b f.z; 'CCO' when empty.
--full forces IS_RERUN (whole visible test, as t-leannet-full) for the code-path test.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / "EXP/EXP002/kernels/probe_lean_net"
_s = importlib.util.spec_from_file_location("b71p", ROOT / "EXP/EXP002/children/child-071/build.py")
B71 = importlib.util.module_from_spec(_s); _s.loader.exec_module(B71)
OLD_NSG = "NETSW_TOP_TH, NETSW_LIB_TH, NETSW_BUDGET_S, NETSW_MAX = 1.5, 0.8, 3600, 100"
NEW_NSG = ("NETSW_TOP_TH, NETSW_LIB_TH, NETSW_BUDGET_S, NETSW_MAX = 1e9, 1e9, 3600, 100   "
           "# lean-NETSW probe: every molecule with network edges")
assert B71.NETSW.count(OLD_NSG) == 1
NETSW = B71.NETSW.replace(OLD_NSG, NEW_NSG).replace("# ---- child-071 (D-2026-10-24-08)", "# ---- lean-NETSW (D-2026-10-24-10) = child-071's block")
OLD_RERUN = "IS_RERUN = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or _sig != '654e030e4173780e945252b4a5adf70b'"
NEW_RERUN = "IS_RERUN = True  # t-leannetsw-full (D-2026-10-24-10): whole visible test; never submitted"
src = lambda c: "".join(c["source"])


def build(full=False):
    nb = json.loads(next(SRC.glob("*.ipynb")).read_text(encoding="utf-8"))
    cells = nb["cells"]
    ni = [i for i, c in enumerate(cells) if B71.NET_MARK in src(c)]
    assert len(ni) == 1
    s = src(cells[ni[0]])
    assert s.endswith(B71.END_MARK)
    cells[ni[0]]["source"] = (s + NETSW).splitlines(keepends=True)
    pr = [c for c in cells if src(c).startswith("# ---- LEAN PROBE lean-NET")]
    assert len(pr) == 1
    p = src(pr[0]).replace("# ---- LEAN PROBE lean-NET: network-derived candidates only.",
                           "# ---- LEAN PROBE lean-NETSW: network-derived candidates + SWAP on network parents only.")
    p = p.replace("cfg='NET'", "cfg='NETSW'")
    assert "cfg='NETSW'" in p
    pr[0]["source"] = p.splitlines(keepends=True)
    if full:
        sw = [c for c in cells if OLD_RERUN in src(c)]
        assert len(sw) == 1
        sw[0]["source"] = src(sw[0]).replace(OLD_RERUN, NEW_RERUN).splitlines(keepends=True)
    cells[0] = dict(cells[0], source=(("> **t-leannetsw-full (D-2026-10-24-10), never submitted:** whole visible test.\n\n" if full else "")
                                      + "**LEAN PROBE lean-NETSW** (CPU, D-2026-10-24-10): lean-NET + SWAP products of the network "
                                      "parents (child-071's block, gate open), r2b order, submitted alone. Not a submission candidate.\n\n"
                                      + src(cells[0])).splitlines(keepends=True))
    for c in cells:
        if c["cell_type"] == "code":
            compile("".join(l for l in src(c).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    meta = json.loads((SRC / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-t-leannetsw-full" if full else "enveda-exp002-probe-lean-netsw"
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
    meta["dataset_sources"] = list(dict.fromkeys(list(meta["dataset_sources"]) + ["rafiurrahman01/enveda-swaplib"]))
    out = ROOT / ("tmp/t_leannetsw_full" if full else "EXP/EXP002/kernels/probe_lean_netsw")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(dict(nb, cells=cells), indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "cells", len(cells))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--full", action="store_true")
    build(ap.parse_args().full)
