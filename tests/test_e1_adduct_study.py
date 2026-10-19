"""Synthetic tests: unequal counts, missing scores, formula isolation and resampling unit."""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

HARNESS = Path(__file__).resolve().parents[1] / "EXP/EXP002/harness"
sys.path.insert(0, str(HARNESS))
spec = importlib.util.spec_from_file_location("adduct_study", HARNESS / "e1_adduct_study.py")
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


def test_equal_mean_differs_from_spectrum_weighting():
    per = {"a": {"x": 1.0, "y": 0.0}, "b": {"x": 0.0, "y": 1.0}}
    assert S.equal_mean(per) == {"x": 0.5, "y": 0.5}
    weighted = S.F.by_adduct_mean({"m": per}, {"m": {"a": 3, "b": 1}}, lambda _: True)
    assert weighted["m"] == {"x": 0.75, "y": 0.25}


def test_invalid_scores_are_missing_not_zero():
    assert S.equal_mean({"a": {"x": None, "y": float("inf")}, "b": {"x": 0.6}}) == {"x": 0.6}


def test_normalization_keeps_formula_groups_separate():
    per = {"a": {"x": 1, "y": 3, "z": 999}}
    norm = S.normalized_mean(per, ["x", "y", "z"], ["f", "f", "other"])
    assert norm == pytest.approx({"x": -1 / np.sqrt(2), "y": 1 / np.sqrt(2)})


def test_degenerate_adduct_does_not_add_evidence():
    assert S.normalized_mean({"a": {"x": 1, "y": 1}}, ["x", "y"], ["f", "f"]) == {}


def test_parity_detects_missing_coverage_and_wrong_weights():
    assert S.parity({"m": {"x": 0.75}}, {"m": {"x": 0.75}})["passed"]
    assert not S.parity({"m": {"x": 0.75}}, {"m": {"x": 0.5}})["passed"]
    assert not S.parity({"m": {"x": 0.75}}, {})["passed"]
    assert not S.parity({}, {})["passed"]


def test_bootstrap_clusters_repeated_identity():
    result = S.compare(np.zeros(3), np.array([1.0, 1.0, 0.0]), ["a", "a", "b"])
    assert result["n"] == 3 and result["unique_identities"] == 2
    assert result["delta"] == pytest.approx(2 / 3)
    assert result["identity_mean_delta"] == 0.5
