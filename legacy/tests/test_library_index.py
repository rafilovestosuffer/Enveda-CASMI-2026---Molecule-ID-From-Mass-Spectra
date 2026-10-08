"""Precursor m/z (+ adduct) index: shortlist << n, identity still rank-1.

Public chemistry / synthetic tables only. No competition parquet.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from legacy.baseline import LibraryRanker
from legacy.library_index import build_library_index, estimate_ram_bytes
from src.metric import parse_ranked_smiles, smiles_to_inchikey14
from legacy.public_library import parse_library_file

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "public_library" / "demo_gnps_like.json"
PUBLIC_PARQUET = ROOT / "data" / "external" / "public_library.parquet"

CAFFEINE = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
CAFFEINE_PEAKS = [[138.066, 100.0], [110.071, 40.0], [195.088, 15.0]]
N_DECOYS = 2500


def _decoy_library() -> pd.DataFrame:
    decoy_mz = np.linspace(400.0, 900.0, N_DECOYS)
    smiles = [CAFFEINE] + [f"C{'C' * (i % 40 + 1)}" for i in range(N_DECOYS)]
    mz = np.concatenate([[195.0877], decoy_mz])
    adduct = ["[M+H]+"] * (N_DECOYS + 1)
    peaks = [CAFFEINE_PEAKS] + [[[float(400.0 + (i % 50)), 1.0]] for i in range(N_DECOYS)]
    formula = ["C8H10N4O2"] + ["C2H6"] * N_DECOYS
    return pd.DataFrame(
        {
            "molecule_id": [f"s{i}" for i in range(N_DECOYS + 1)],
            "normalized_smiles": smiles,
            "precursor_mz": mz,
            "adduct": adduct,
            "peaks": peaks,
            "molecular_formula": formula,
        }
    )


def test_index_query_does_not_scan_full_library():
    lib = _decoy_library()
    index = build_library_index(lib, window_da=0.5, window_ppm=20.0, max_candidates=64)
    n = len(index)
    assert n == N_DECOYS + 1
    idx = index.query_indices(195.0877, "[M+H]+")
    assert index.last_used_window is True
    assert index.last_method in {"adduct_mz", "mz_window"}
    assert 1 <= int(idx.size) <= 64
    assert int(idx.size) < n // 10
    assert index.last_n_candidates == int(idx.size)
    assert index.last_n_candidates < n
    # Da buckets around 195 must not contain the 400–900 decoy mass.
    touched = 0
    for bid in index.buckets_for_query(195.0877):
        part = index.da_buckets.get(bid)
        if part is not None:
            touched += int(part.size)
    assert touched < n // 10
    ram = estimate_ram_bytes(n, mean_peaks=8)
    assert ram < 50_000_000


def test_ranker_identity_rank1_without_full_scan():
    lib = _decoy_library()
    queries = pd.DataFrame(
        {
            "molecule_id": ["q_caf"],
            "precursor_mz": [195.0877],
            "adduct": ["[M+H]+"],
            "peaks": [CAFFEINE_PEAKS],
        }
    )
    ranker = LibraryRanker(
        k=25,
        window_da=0.5,
        config={"formula": {"enabled": False}, "spectrum": {"enabled": True}},
    )
    ranker.fit(lib)
    assert ranker.index is not None
    assert getattr(ranker, "_library", None) is None
    pred = ranker.predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(CAFFEINE)
    assert ranker.last_n_candidates < len(ranker.index)
    assert ranker.last_n_candidates < N_DECOYS // 10
    assert ranker.index.last_used_window is True


def test_demo_fixture_index_identity_is_rank_one():
    library = parse_library_file(FIXTURE)
    caf = library.iloc[0]
    queries = pd.DataFrame(
        {
            "molecule_id": ["q_caf"],
            "precursor_mz": [float(caf["precursor_mz"])],
            "adduct": [str(caf["adduct"])],
            "peaks": [caf["peaks"]],
        }
    )
    ranker = LibraryRanker(k=25)
    ranker.fit(library)
    pred = ranker.predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(CAFFEINE)
    assert ranker.index is not None
    assert ranker.last_n_candidates <= len(ranker.index)
    assert ranker.last_n_candidates >= 1


@pytest.mark.skipif(not PUBLIC_PARQUET.exists(), reason="public_library.parquet not fetched")
def test_public_parquet_builds_index_once():
    df = pd.read_parquet(PUBLIC_PARQUET)
    n = int(len(df))
    assert n >= 1000
    assert "smiles" in df.columns and "precursor_mz" in df.columns
    assert int(df["precursor_mz"].notna().sum()) == n
    sample = df.iloc[: min(80, n)].copy()
    index = build_library_index(sample, window_da=0.5, max_candidates=256)
    assert len(index) == len(sample)
    mz = float(sample["precursor_mz"].dropna().iloc[0])
    adduct = str(sample["adduct"].iloc[0]) if "adduct" in sample.columns else ""
    idx = index.query_indices(mz, adduct)
    assert index.last_used_window is True or index.last_method == "neighbor_fallback"
    assert 1 <= int(idx.size) <= max(256, index.max_candidates)
    ranker = LibraryRanker(
        k=25,
        window_da=0.5,
        config={"formula": {"enabled": False}, "spectrum": {"enabled": True}},
    )
    ranker.fit(sample)
    assert ranker.index is not None
    assert len(ranker.index) == len(index)
    assert getattr(ranker, "_library", None) is None
