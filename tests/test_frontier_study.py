"""expA67 / child-024: the replayed public rules change exactly what they claim to change."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import frontier_study as F  # noqa: E402
import production_replay as P  # noqa: E402

KEYS = {"A": "ka", "B": "kb", "C": "kc", "X": "kx", "A2": "ka"}


def key(s):
    return KEYS.get(s)


def hedge(lists, eng):
    import rdkit.Chem as Chem
    real = Chem.MolFromSmiles
    Chem.MolFromSmiles = lambda s: object()          # synthetic tokens stand in for parsable SMILES
    try:
        return F.e2rank2(lists, eng, key)
    finally:
        Chem.MolFromSmiles = real


def test_hedge_inserts_engine2_top1_at_rank2_only_on_disagreement():
    out, st = hedge({"m1": ["A", "B", "C"], "m2": ["A", "B"], "m3": ["A", "B"]},
                    {"m1": {"smiles": ["X", "A"]}, "m2": {"smiles": ["A2", "C"]}, "m3": {"smiles": []}})
    assert out["m1"] == ["A", "X", "B", "C"]
    assert out["m2"] == ["A", "B"]                       # same metric key as rank 1: unchanged
    assert out["m3"] == ["A", "B"]                       # no engine-2 list: unchanged
    assert st == dict(rows=3, x1_missing=1, x1_invalid=0, same_as_r1=1, guess=1)


def test_hedge_dedups_and_caps_at_25():
    toks = ["A", "B"] + [f"T{i}" for i in range(23)] + ["X"]
    out, _ = hedge({"m": toks[:25]}, {"m": {"smiles": ["B"]}})
    assert out["m"][:3] == ["A", "B", "T0"] and len(out["m"]) == 25
    assert len(set(out["m"])) == 25


def test_rel150_changes_one_literal_of_the_merge_cell():
    base, new = P.source_cells(), F.cells_for(rel=150)
    assert [k for k in base if base[k] != new[k]] == ["merge"]
    assert base["merge"].replace(F.REL_OLD, "or (rel > 150.0):") == new["merge"]


def test_e006_changes_fusion_window_fallback_and_consensus_only():
    base, new = P.source_cells(), F.cells_for(e006=True)
    assert sorted(k for k in base if base[k] != new[k]) == ["consensus", "fuse"]
    assert "FUSE_N = 40" in new["fuse"] and "(ice if CELL19_ICE else {})" in new["fuse"]
    assert new["consensus"].strip() == "pass"


def test_child024_notebook_is_child020_plus_the_rel150_literal():
    parent = json.loads(P.NOTEBOOK.read_text(encoding="utf-8"))
    child = json.loads((ROOT / "EXP/EXP002/kernels/c024_c020_rel150/enveda-exp002-c024-c020-rel150.ipynb")
                       .read_text(encoding="utf-8"))
    diff = [i for i, (a, b) in enumerate(zip(parent["cells"], child["cells"])) if a["source"] != b["source"]]
    assert len(parent["cells"]) == len(child["cells"])
    assert [parent["cells"][i]["cell_type"] for i in diff] == ["markdown", "code"]
    a, b = ("".join(parent["cells"][diff[1]]["source"]), "".join(child["cells"][diff[1]]["source"]))
    assert a.replace(F.REL_OLD, "or (rel > 150.0):") == b
    meta = json.loads((ROOT / "EXP/EXP002/kernels/c024_c020_rel150/kernel-metadata.json").read_text())
    parent_meta = json.loads((P.NOTEBOOK.parent / "kernel-metadata.json").read_text())
    assert meta["dataset_sources"] == parent_meta["dataset_sources"] and not meta["enable_internet"]
    assert meta["id"] == "rafiurrahman01/enveda-exp002-c024-c020-rel150"
