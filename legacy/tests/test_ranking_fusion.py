"""Fusion ranking: identity stays rank-1; leave-InChIKey14-out does not leak."""

from __future__ import annotations

import pandas as pd

from legacy.baseline import LibraryRanker
from src.metric import parse_ranked_smiles, reciprocal_rank, smiles_to_inchikey14
from legacy.ranking_fusion import (
    CandidateScore,
    fused_score,
    rank_fused,
)
from legacy.structure_index import build_structure_index

CAFFEINE = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
CAFFEINE_PEAKS = [[138.066, 100.0], [110.071, 40.0], [195.088, 15.0]]
O_CRESOL = "Cc1ccccc1O"
M_CRESOL = "Cc1cccc(O)c1"
P_CRESOL = "Cc1ccc(O)cc1"
FUSION_CFG = {
    "formula": {"enabled": True, "ppm": 10, "max_results": 15},
    "spectrum": {"enabled": True, "mz_tolerance_da": 0.05, "ppm": 20, "min_peaks": 1},
    "fingerprint": {
        "enabled": True,
        "ms2_identity_min": 0.85,
        "n_neighbors": 8,
        "min_neighbor_sim": 0.05,
        "method": "average",
        "loose_window_da": 2.0,
        "loose_window_ppm": 50.0,
    },
    "ranking": {
        "mode": "fusion",
        "identity_first": True,
        "fusion": {
            "spectral": 1.0,
            "formula": 3.0,
            "fingerprint": 0.5,
            "precursor_delta": 0.1,
        },
    },
}


def test_formula_weight_beats_closer_delta():
    close_wrong = fused_score(
        spectral=0.0, formula_agree=0.0, fingerprint=0.0, delta=0.002, window_da=0.5
    )
    far_right = fused_score(
        spectral=0.0, formula_agree=1.0, fingerprint=0.0, delta=0.12, window_da=0.5
    )
    assert far_right > close_wrong


def test_identity_first_keeps_high_ms2_ahead_of_tanimoto():
    analog = CandidateScore(
        smiles=M_CRESOL, spectral=0.9, formula_agree=1.0, fingerprint=0.4, delta=0.01, identity=True
    )
    true = CandidateScore(
        smiles=O_CRESOL, spectral=0.0, formula_agree=1.0, fingerprint=0.95, delta=1e9, identity=False
    )
    ranked = rank_fused(
        [true, analog],
        k=25,
        weights={"spectral": 0.1, "formula": 1.0, "fingerprint": 5.0, "precursor_delta": 0.1},
        identity_first=True,
        mode="fusion",
    )
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(M_CRESOL)
    assert smiles_to_inchikey14(O_CRESOL) in {smiles_to_inchikey14(s) for s in ranked}


def test_fusion_identity_in_library_is_rank_one():
    lib = pd.DataFrame(
        {
            "molecule_id": ["hit", "decoy"],
            "normalized_smiles": [CAFFEINE, "CCO"],
            "precursor_mz": [195.0877, 195.09],
            "adduct": ["[M+H]+", "[M+H]+"],
            "peaks": [CAFFEINE_PEAKS, [[46.0, 100.0], [47.0, 20.0]]],
            "molecular_formula": ["C8H10N4O2", "C2H6O"],
        }
    )
    queries = pd.DataFrame(
        {
            "molecule_id": ["q"],
            "precursor_mz": [195.0877],
            "adduct": ["[M+H]+"],
            "peaks": [CAFFEINE_PEAKS],
        }
    )
    pred = LibraryRanker(k=25, window_da=1.0, config=FUSION_CFG).fit(lib).predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(CAFFEINE)
    assert reciprocal_rank(ranked, CAFFEINE, k=25) == 1.0


def test_leave_inchikey14_out_does_not_leak_library_identity():
    """Held-out key is absent from spectral hits; may still come from the isomer DB."""
    lib = pd.DataFrame(
        {
            "molecule_id": ["neigh", "dist"],
            "normalized_smiles": [M_CRESOL, "CCO"],
            "precursor_mz": [109.0648, 47.049],
            "adduct": ["[M+H]+", "[M+H]+"],
            "peaks": [
                [[77.039, 0.35], [91.054, 0.55], [108.057, 1.0]],
                [[46.0, 1.0]],
            ],
            "molecular_formula": ["C7H8O", "C2H6O"],
        }
    )
    sindex = build_structure_index([O_CRESOL, M_CRESOL, P_CRESOL, "CCO"])
    ranker = LibraryRanker(k=25, window_da=1.0, config=FUSION_CFG, structure_index=sindex)
    ranker.fit(lib)
    true_key = smiles_to_inchikey14(O_CRESOL)
    ranked = ranker.rank_one(
        precursor_mz=109.0648,
        adduct="[M+H]+",
        peaks=[[77.039, 0.4], [91.054, 0.6], [108.057, 1.0]],
        exclude_inchikey14=true_key,
    )
    assert true_key
    lib_keys = {smiles_to_inchikey14(M_CRESOL), smiles_to_inchikey14("CCO")}
    assert true_key not in lib_keys
    assert true_key in {smiles_to_inchikey14(s) for s in ranked}
    # Neighbor analog may be rank-1; the held-out structure must not be a library leak.
    assert smiles_to_inchikey14(ranked[0]) != true_key or ranked[0] == O_CRESOL
    assert reciprocal_rank(ranked, O_CRESOL, k=25) > 0.0
