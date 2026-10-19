"""Probe kernels: the final cell writes one candidate per molecule exactly as documented (synthetic namespace)."""
import json
import os
from pathlib import Path
import subprocess
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
PY = ROOT / ".venv/Scripts/python.exe"


def _cell(head):
    subprocess.run([str(PY if PY.exists() else sys.executable), str(ROOT / "EXP/EXP002/children/probes/build.py"), head],
                   check=True, capture_output=True)
    nb = json.loads((ROOT / f"EXP/EXP002/kernels/probe_{head}_top1/enveda-exp002-probe-{head}-top1.ipynb")
                    .read_text(encoding="utf-8"))
    code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    assert any("GEN_TOP = {str(m): v[0][0]" in c for c in code)
    return code[-1]


# m1: promoted PubChem P differs from F | m2: generated P differs from F | m3: P is a pool candidate |
# m4: engine-2 top-1 differs from F | m5: everything agrees
SUB = [("m1", "F1;A"), ("m2", "F2;B"), ("m3", "F3"), ("m4", "F4"), ("m5", "F5")]
NS = dict(PREFUSION_LISTS={"m1": ["PC1", "F1"], "m2": ["G2"], "m3": ["P3"], "m4": ["F4"], "m5": ["F5"]},
          BASE_TAIL_CANDIDATES={"m1": ["F1"], "m2": ["G2", "F2"], "m3": ["P3", "F3"], "m4": ["F4"], "m5": ["F5"]},
          GEN_TOP={"m2": "G2"}, ENG={"m1": {"smiles": ["F1"]}, "m4": {"smiles": ["E4"]}, "m5": {"smiles": ["F5"]}},
          PC={"m1": {"pc": ["PC1"]}, "m3": {"pc": ["Q3"]}})
WANT = {"final": ["F1", "F2", "F3", "F4", "F5"], "pclock": ["PC1", "F2", "F3", "F4", "F5"],
        "genlock": ["F1", "G2", "F3", "F4", "F5"], "e2swap": ["F1", "F2", "F3", "E4", "F5"],
        "pc": ["PC1", "CCO", "Q3", "CCO", "CCO"], "gen": ["CCO", "G2", "CCO", "CCO", "CCO"],
        "eng2": ["F1", "CCO", "CCO", "E4", "F5"],
        # 18 Oct disagreement heads: X or F only where the rule's X differs from F; final2 = F's rank-2 candidate
        "pcdis": ["PC1", "CCO", "CCO", "CCO", "CCO"], "pcdisF": ["F1", "CCO", "CCO", "CCO", "CCO"],
        "e2dis": ["CCO", "CCO", "CCO", "E4", "CCO"], "e2disF": ["CCO", "CCO", "CCO", "F4", "CCO"],
        "final2": ["A", "B", "CCO", "CCO", "CCO"],
        # 18 Oct source sublists (D-2026-10-18-08): one source's candidates, deduplicated by metric key, up to 25
        "gensub": ["CCO", "G2", "CCO", "CCO", "CCO"], "poolsub": ["F1", "F2", "P3;F3", "F4", "F5"],
        "e2sub": ["F1", "CCO", "CCO", "E4", "F5"], "pcsub": ["PC1", "CCO", "Q3", "CCO", "CCO"]}
NS["GEN_GEN"] = {"m2": ["G2"]}
NS["POOL_ONLY"] = {"m1": ["F1"], "m2": ["F2"], "m3": ["P3", "F3"], "m4": ["F4"], "m5": ["F5"]}


@pytest.mark.parametrize("head", sorted(WANT))
def test_probe_cell(tmp_path, head):
    cell = _cell(head)
    pd.DataFrame(SUB, columns=["molecule_id", "smiles"]).to_csv(tmp_path / "submission.csv", index=False)
    ns = dict(pd=pd, json=json, metric_identity=lambda s: s, PROBE_HEAD=head, **NS)
    cwd = os.getcwd()
    try:
        os.chdir(tmp_path)
        exec(cell, ns)
        got = pd.read_csv("submission.csv", dtype=str).smiles.tolist()
    finally:
        os.chdir(cwd)
    assert got == WANT[head]
