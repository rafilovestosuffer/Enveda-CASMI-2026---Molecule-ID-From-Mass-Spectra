"""child-029/030 (expA76): the notebook GEN cell equals harness/gen_study.py GEN_BLOCK on the same inputs."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import gen_study as G  # noqa: E402

PY = ROOT / ".venv/Scripts/python.exe"


def _cells(mode):
    subprocess.run([str(PY if PY.exists() else sys.executable), str(ROOT / "EXP/EXP002/children/child-029/build.py"),
                    mode, "c028"], check=True, capture_output=True)
    num = "029" if mode == "r2" else "030"
    nb = json.loads((ROOT / f"EXP/EXP002/kernels/c{num}_c028_gen{mode}/enveda-exp002-c{num}-c028-gen{mode}.ipynb")
                    .read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def _fixture(tmp_path):
    rows = [("m1", "A;B;C"), ("m2", "X;G2;Y"), ("m3", "P;Q"), ("m4", "G4;R;S"), ("m5", "U;V")]
    pd.DataFrame(rows, columns=["molecule_id", "smiles"]).to_csv(tmp_path / "submission.csv", index=False)
    gen_top = {"m1": "C", "m2": "G2", "m3": "Z", "m4": "G4", "m5": "W"}
    prefusion = {"m1": ["C", "A"], "m2": ["G2"], "m3": ["P", "Z"], "m4": ["G4"], "m5": ["W", "U"]}
    return gen_top, prefusion


def _run(code, tmp_path, gen_top, prefusion, mode):
    ns = dict(pd=pd, json=json, GEN_TOP=gen_top, PREFUSION_LISTS=prefusion, metric_identity=lambda s: s,
              IS_RERUN=False, GEN_MODE=mode, GEN_TAGS=[0], GEN_TAG_PATH=str(tmp_path / "tag.json"))
    cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        exec(code, ns)
        return pd.read_csv("submission.csv", dtype=str).smiles.tolist()
    finally:
        os.chdir(cwd)


@pytest.mark.parametrize("mode", ["r2", "lock"])
def test_gen_cell_matches_study_block(tmp_path, mode):
    code = _cells(mode)
    cell = code[-1]
    assert cell.startswith("# ---- child-") and f"GEN_MODE = {mode!r}" in cell
    base = [c for c in code if "BASE_TAIL_CANDIDATES = {str(k)" in c][0]
    assert "GEN_TOP = {str(m): v[0][0]" in base
    gen_top, pre = _fixture(tmp_path)
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    for d in ("a", "b"):
        pd.read_csv(tmp_path / "submission.csv").to_csv(tmp_path / d / "submission.csv", index=False)
    got = _run(cell, tmp_path / "a", gen_top, pre, mode)
    want = _run(G.GEN_BLOCK, tmp_path / "b", gen_top, pre, mode)
    assert got == want
    if mode == "r2":
        assert got == ["A;C;B", "X;G2;Y", "P;Q", "G4;R;S", "U;W;V"]
    else:
        assert got == ["C;A;B", "G2;X;Y", "P;Q", "G4;R;S", "W;U;V"]
