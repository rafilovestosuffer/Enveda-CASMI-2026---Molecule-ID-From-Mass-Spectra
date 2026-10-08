"""MS2 modified cosine / entropy on synthetic peaks and the public GNPS slice.

No competition parquet. Do not print library SMILES or peak lists.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from legacy.baseline import LibraryRanker
from src.metric import parse_ranked_smiles, smiles_to_inchikey14
from legacy.public_library import parse_library_file
from legacy.spectrum_sim import (
    bin_peaks,
    entropy_similarity,
    intensity_cosine,
    modified_cosine,
    parse_peak_list,
    peaks_from_parts,
    score_spectra,
)

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "public_library" / "demo_gnps_like.json"
MMV_MGF = ROOT / "data" / "external" / "gnps_mmv_positive.mgf"

CAFFEINE = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
CAFFEINE_PEAKS = [[138.066, 100.0], [110.071, 40.0], [195.088, 15.0]]
GLUCOSE_PEAKS = [[163.06, 80.0], [145.05, 40.0], [85.03, 100.0]]
METHYLENE = 14.01565


def test_parse_peak_list_formats():
    packed = parse_peak_list(CAFFEINE_PEAKS)
    assert packed.shape == (3, 2)
    from_json = parse_peak_list("[[138.066, 100.0], [110.071, 40.0], [195.088, 15.0]]")
    assert from_json.shape[0] == 3
    mgf = parse_peak_list("138.066 100\n110.071 40\n195.088 15")
    assert mgf.shape[0] == 3
    two_col = peaks_from_parts(
        mzs=np.array([138.066, 110.071, 195.088]),
        intensities=np.array([100.0, 40.0, 15.0]),
    )
    assert two_col.shape[0] == 3
    assert parse_peak_list(None).shape[0] == 0
    assert parse_peak_list("not-peaks").shape[0] == 0
    assert parse_peak_list("").shape[0] == 0


def test_identity_scores_are_one():
    scores = score_spectra(CAFFEINE_PEAKS, CAFFEINE_PEAKS, 195.0877, 195.0877)
    assert scores.modified_cosine == pytest.approx(1.0, abs=1e-9)
    assert scores.cosine == pytest.approx(1.0, abs=1e-9)
    assert scores.entropy == pytest.approx(1.0, abs=1e-9)
    assert scores.binned_cosine == pytest.approx(1.0, abs=1e-9)


def test_unrelated_spectra_low_similarity():
    scores = score_spectra(CAFFEINE_PEAKS, GLUCOSE_PEAKS, 195.0877, 181.0707)
    assert scores.modified_cosine < 0.05
    assert scores.cosine < 0.05
    assert entropy_similarity(CAFFEINE_PEAKS, GLUCOSE_PEAKS) < 0.4


def test_shifted_analogue_uses_modified_cosine():
    parent = np.array([[100.0, 80.0], [150.0, 40.0], [200.0, 100.0]], dtype=float)
    analogue = parent.copy()
    analogue[:, 0] += METHYLENE
    parent_mz = 200.0
    analogue_mz = 200.0 + METHYLENE
    mod = modified_cosine(analogue, parent, analogue_mz, parent_mz)
    unshifted = intensity_cosine(analogue, parent)
    assert mod == pytest.approx(1.0, abs=1e-6)
    assert unshifted < 0.05
    assert mod > unshifted + 0.8


def test_bin_peaks_merges_neighbors():
    peaks = [[100.001, 10.0], [100.004, 5.0], [110.0, 20.0]]
    binned = bin_peaks(peaks, bin_width=0.01)
    assert binned.shape[0] == 2
    assert float(binned[binned[:, 0] < 105, 1].sum()) == pytest.approx(15.0)


def test_demo_fixture_identity_is_rank_one():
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
    pred = LibraryRanker(k=25).fit(library).predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(CAFFEINE)
    assert len(ranked) <= 25


def test_ms2_modified_cosine_beats_closer_mass_decoy():
    """Matching peaks beat a closer precursor with the wrong spectrum (formula off)."""
    lib = pd.DataFrame(
        {
            "molecule_id": ["hit", "decoy"],
            "normalized_smiles": [CAFFEINE, "CCO"],
            "precursor_mz": [195.20, 195.09],
            "adduct": ["[M+H]+", "[M+H]+"],
            "peaks": [CAFFEINE_PEAKS, [[46.0, 100.0], [47.0, 20.0]]],
        }
    )
    queries = pd.DataFrame(
        {
            "molecule_id": ["q"],
            "precursor_mz": [195.0881],
            "adduct": ["[M+H]+"],
            "peaks": [CAFFEINE_PEAKS],
        }
    )
    pred = LibraryRanker(
        k=25,
        window_da=1.0,
        config={"formula": {"enabled": False}, "spectrum": {"enabled": True}},
    ).fit(lib).predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(CAFFEINE)


def test_no_query_peaks_falls_back_to_precursor():
    lib = pd.DataFrame(
        {
            "molecule_id": ["hit", "decoy"],
            "normalized_smiles": [CAFFEINE, "CCO"],
            "precursor_mz": [195.20, 195.09],
            "adduct": ["[M+H]+", "[M+H]+"],
            "peaks": [CAFFEINE_PEAKS, [[46.0, 100.0], [47.0, 20.0]]],
        }
    )
    queries = pd.DataFrame(
        {
            "molecule_id": ["q"],
            "precursor_mz": [195.0881],
            "adduct": ["[M+H]+"],
        }
    )
    pred = LibraryRanker(
        k=25,
        window_da=1.0,
        config={"formula": {"enabled": False}, "spectrum": {"enabled": True}},
    ).fit(lib).predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14("CCO")


@pytest.mark.skipif(not MMV_MGF.exists(), reason="GNPS MMV slice not fetched")
def test_mmv_self_spectra_rank_identity_first():
    library = parse_library_file(MMV_MGF)
    assert len(library) >= 10
    ranker = LibraryRanker(
        k=25,
        window_da=0.5,
        config={"formula": {"enabled": False}, "spectrum": {"enabled": True}},
    ).fit(library)
    idxs = [0, 10, 20, 50, min(80, len(library) - 1)]
    n_rank1 = 0
    identity_scores: list[float] = []
    for i in idxs:
        row = library.iloc[int(i)]
        self_score = modified_cosine(
            row["peaks"],
            row["peaks"],
            float(row["precursor_mz"]),
            float(row["precursor_mz"]),
        )
        identity_scores.append(self_score)
        queries = pd.DataFrame(
            {
                "molecule_id": [f"q{i}"],
                "precursor_mz": [row["precursor_mz"]],
                "adduct": [row["adduct"]],
                "peaks": [row["peaks"]],
            }
        )
        pred = ranker.predict(queries)
        ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
        true_key = smiles_to_inchikey14(str(row["smiles"]))
        pred_key = smiles_to_inchikey14(ranked[0]) if ranked else None
        if true_key and true_key == pred_key:
            n_rank1 += 1
    assert min(identity_scores) == pytest.approx(1.0, abs=1e-6)
    assert n_rank1 == len(idxs)
    assert len(ranked) <= 25
