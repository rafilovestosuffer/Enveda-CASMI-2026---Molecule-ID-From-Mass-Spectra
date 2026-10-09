"""Stages-mode harness replay on public chemistry only. No competition rows."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.npx_harness import decide, score_stages

CAFFEINE = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
DECOY = "CCO"
MID = "v_test"


def _stage(tmp: Path) -> Path:
    stage = tmp / "stage"
    stage.mkdir()
    base = {
        MID: [
            [DECOY, CAFFEINE],
            ["k0", "k1"],
            0.0,
            [1.0, 1.0],
            ["C2H6O", "C8H10N4O2"],
            [0, 1],
        ]
    }
    (stage / "base.json").write_text(json.dumps(base), encoding="utf-8")
    (stage / "meta.json").write_text(
        json.dumps({"mol_order": [MID], "sample_ids": [MID]}), encoding="utf-8"
    )
    pd.DataFrame({"molecule_id": [MID], "smiles": [CAFFEINE]}).to_csv(
        stage / "val_labels.csv", index=False
    )
    np.save(tmp / "pool_pop.npy", np.array([0.0, 10.0], np.float32))
    return stage


def test_stages_catalogue_bit_promotes_flagged_candidate(tmp_path: Path) -> None:
    stage = _stage(tmp_path)
    np.save(tmp_path / "pool_np.npy", np.array([0, 2], np.uint8))
    scores = score_stages(stage, [{"NP_BONUS": 0.5}], Path(__file__).resolve().parents[1] / "vendor" / "fork_src")
    assert scores[0]["all"].tolist() == [1.0]


def test_stages_popularity_promotes_truth(tmp_path: Path) -> None:
    stage = _stage(tmp_path)
    scores = score_stages(stage, [{}, {"POP_MU": 5.0}], Path(__file__).resolve().parents[1] / "vendor" / "fork_src")
    assert scores[0]["all"].tolist() == [0.5]
    assert scores[1]["all"].tolist() == [1.0]


def test_stages_drop_truth_removes_pool_answer(tmp_path: Path) -> None:
    stage = _stage(tmp_path)
    scores = score_stages(stage, [{}], Path(__file__).resolve().parents[1] / "vendor" / "fork_src",
                          drop_truth=True, mask="dbdrop")
    assert list(scores[0]) == ["dbdrop"]
    assert scores[0]["dbdrop"].tolist() == [0.0]


def _row(name, mrr, lo, hi, top1=0.0):
    return {"variant": name, "all": {"mrr25": mrr, "top1": top1, "delta": mrr - 0.5,
                                    "ci": [lo, hi], "n": 10}}


def test_decide_names_the_built_kernel_when_the_interval_is_above_zero():
    rows = [
        _row("kernel with forward models", 0.50, 0.0, 0.0, 0.3),
        _row("same alpha 0.2", 0.60, 0.01, 0.15, 0.4),
        _row("same with fusion off", 0.70, 0.10, 0.30, 0.6),
    ]
    d = decide(rows)
    assert d["action"] == "submit"
    assert d["kernel"] == "rafiurrahman01/enveda-exp002-c001a-alpha0p0"
    assert d["variant"] == "same with fusion off"
    assert "-v <pushed version>" in d["command"]


def test_decide_holds_when_the_interval_includes_zero():
    rows = [
        _row("kernel with forward models", 0.50, 0.0, 0.0),
        _row("same with fusion off", 0.52, -0.01, 0.05, 0.4),
    ]
    d = decide(rows)
    assert d["action"] == "hold"
    assert d["kernel"] is None


def test_decide_holds_a_winner_that_has_no_kernel():
    rows = [
        _row("kernel with forward models", 0.50, 0.0, 0.0),
        _row("same with ICE weight 0", 0.80, 0.10, 0.30, 0.7),
    ]
    d = decide(rows)
    assert d["action"] == "hold"
    assert d["kernel"] is None
    assert d["variant"] == "same with ICE weight 0"


def test_stages_drop_truth_recovers_answer_from_pubchem(tmp_path: Path) -> None:
    stage = _stage(tmp_path)
    pc = {MID: {"pc": [CAFFEINE], "pc_fz": [400.0], "pc_keys": ["k1"], "fz_top": None, "best_pool_fz": 100.0,
                "target": 194.08}}
    (stage / "pc.json").write_text(json.dumps(pc), encoding="utf-8")
    scores = score_stages(stage, [{}], Path(__file__).resolve().parents[1] / "vendor" / "fork_src",
                          drop_truth=True, mask="dbdrop")
    assert scores[0]["dbdrop"][0] > 0.0


def test_stages_drop_truth_base_keeps_engine2(tmp_path: Path) -> None:
    stage = _stage(tmp_path)
    (stage / "eng.json").write_text(json.dumps({MID: {"smiles": [CAFFEINE], "keys": ["k1"]}}), encoding="utf-8")
    fs = Path(__file__).resolve().parents[1] / "vendor" / "fork_src"
    both = score_stages(stage, [{}], fs, drop_truth=True, mask="dbdrop")
    base_only = score_stages(stage, [{}], fs, drop_truth="base", mask="eng2only")
    assert both[0]["dbdrop"][0] == 0.0
    assert base_only[0]["eng2only"][0] > 0.0
