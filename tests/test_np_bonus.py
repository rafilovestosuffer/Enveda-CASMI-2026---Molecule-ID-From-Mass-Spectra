"""Catalogue-bit bonus reorders pool candidates and leaves the old prior unchanged."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "external" / "fork_src"))
import fusion_core as fc  # noqa: E402


def test_np_bonus_promotes_curated_candidate_only():
    smis = ["plain", "curated"]
    keys = ["a", "b"]
    scs = [1.0, 1.0]
    forms = ["C2", "C2"]
    pids = [0, 1]
    pool_pop = np.array([0.0, 0.0])
    pool_np = np.array([0, 2])  # bit 1 = LOTUS
    out, _, _, _, _ = fc.popularity_reorder(smis, keys, scs, forms, pids, pool_pop, 0.0, pool_np, 0.5)
    assert out == ["curated", "plain"]
    same, _, _, _, _ = fc.popularity_reorder(smis, keys, scs, forms, pids, pool_pop, 0.0, pool_np, 0.0)
    assert same == ["plain", "curated"]


def test_global_pop_still_orders_without_catalogue_bit():
    smis = ["low", "high"]
    out, _, _, _, _ = fc.popularity_reorder(
        smis, ["a", "b"], [1.0, 1.0], ["C", "C"], [0, 1], np.array([0.0, 5.0]), 0.25
    )
    assert out == ["high", "low"]
