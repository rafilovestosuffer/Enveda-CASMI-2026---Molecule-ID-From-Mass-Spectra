"""Stages-mode harness replay on public chemistry only. No competition rows."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.npx_harness import score_stages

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


def test_stages_drop_truth_recovers_answer_from_pubchem(tmp_path: Path) -> None:
    stage = _stage(tmp_path)
    pc = {MID: {"pc": [CAFFEINE], "pc_fz": [400.0], "pc_keys": ["k1"], "fz_top": None, "best_pool_fz": 100.0,
                "target": 194.08}}
    (stage / "pc.json").write_text(json.dumps(pc), encoding="utf-8")
    scores = score_stages(stage, [{}], Path(__file__).resolve().parents[1] / "vendor" / "fork_src",
                          drop_truth=True, mask="dbdrop")
    assert scores[0]["dbdrop"][0] > 0.0
