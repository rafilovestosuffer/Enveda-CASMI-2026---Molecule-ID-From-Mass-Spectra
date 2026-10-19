"""child-028 (expA72): the built notebooks carry exactly the ranking edit the c027 stack study replayed."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import c027_stack_study as S  # noqa: E402

PY = ROOT / ".venv/Scripts/python.exe"
VARIANTS = ("e1gap", "e1gap_lock", "e1all_lock")


def _cells(path):
    nb = json.loads(path.read_text(encoding="utf-8"))
    return ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]


def _strip_head(text, n):
    lines = text.splitlines(keepends=True)
    return "".join(lines[n:])


@pytest.mark.parametrize("variant", VARIANTS)
def test_child028_matches_study_cells(variant):
    subprocess.run([str(PY if PY.exists() else sys.executable), str(ROOT / "EXP/EXP002/children/child-028/build.py"),
                    variant], check=True, capture_output=True)
    slug = f"enveda-exp002-c028-c027-{variant.replace('_', '')}"
    code = _cells(ROOT / f"EXP/EXP002/kernels/c028_c027_{variant}/{slug}.ipynb")
    ov = [c for c in code if "def metric_fusion(" in c]
    co = [c for c in code if "def consensus_backfill(" in c]
    assert len(ov) == len(co) == 1
    study = S.cells_for(S.VARIANTS[variant])
    s_ov = _strip_head(study["overlay"], 5).replace(S.FRAG_GAP_BUILD, "", 1)
    s_co = _strip_head(study["consensus"], 5).split("\nUSE_E2R2 = ")[0]
    assert _strip_head(ov[0], 4) == s_ov
    assert _strip_head(co[0], 4) == s_co
    stage = [c for c in code if "def gl_of(m):" in c]
    assert len(stage) == 1 and stage[0].count("E1_SCORES = gl_fuse.run_gl(E1_PKG") == 1
    assert "C20_W_E1" not in "\n".join(code) and "child-015 PubChem reorder" not in "\n".join(code)
    meta = json.loads((ROOT / f"EXP/EXP002/kernels/c028_c027_{variant}/kernel-metadata.json").read_text())
    assert "rafiurrahman01/enveda-glacier-ft" in meta["dataset_sources"] and meta["enable_internet"] is False
    assert "sergiomalv/casmi-chebi-lmsd-structures" in meta["dataset_sources"]
