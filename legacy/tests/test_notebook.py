"""Notebook writes a host-valid CSV: unique molecule_id, ≤25 SMILES, no labels from test."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.metric import mrr_at_k, parse_ranked_smiles
from src.io_utils import read_table

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "casmi_like"


def _ensure_fixture() -> None:
    if not (FIXTURE / "train.parquet").exists():
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "casmi_like_build", FIXTURE / "build.py"
        )
        mod = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(mod)
        mod.build(FIXTURE)


def test_notebook_empty_library_still_writes_valid_csv():
    from legacy.notebooks.submission_baseline import ranked_from_libraries
    from src.io_utils import validate_submission_frame
    from src.metric import parse_ranked_smiles

    queries = pd.DataFrame(
        {
            "molecule_id": ["m1", "m1", "m2"],
            "precursor_mz": [100.0, 100.1, 200.0],
            "adduct": ["[M+H]+", "[M+H]+", "[M-H]-"],
        }
    )
    pred = ranked_from_libraries(queries, [], {}, k=25, query_id="molecule_id")
    out = validate_submission_frame(pred, "molecule_id", "smiles")
    assert out["molecule_id"].nunique() == len(out) == 2
    for cell in out["smiles"]:
        parts = parse_ranked_smiles(cell, k=30)
        assert 1 <= len(parts) <= 25


def test_notebook_missing_peak_columns_do_not_crash():
    from legacy.notebooks.submission_baseline import ranked_from_libraries
    from src.io_utils import validate_submission_frame

    queries = pd.DataFrame(
        {
            "molecule_id": ["m1", "m2"],
            "precursor_mz": [195.0881, 181.0707],
            "adduct": ["[M+H]+", "[M+H]+"],
            "ms2_mzs": [None, None],
            "ms2_normalized_intensities": [None, None],
        }
    )
    lib = pd.DataFrame(
        {
            "normalized_smiles": ["CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "CCO"],
            "precursor_mz": [195.0877, 47.049],
            "adduct": ["[M+H]+", "[M+H]+"],
        }
    )
    pred = ranked_from_libraries(queries, [lib], {}, k=25, query_id="molecule_id")
    out = validate_submission_frame(pred, "molecule_id", "smiles")
    assert out["molecule_id"].nunique() == len(out) == 2
    for cell in out["smiles"]:
        parts = parse_ranked_smiles(cell, k=30)
        assert 1 <= len(parts) <= 25


def test_notebook_weak_ms2_fingerprint_fill_caps_at_25():
    from legacy.notebooks.submission_baseline import ranked_from_libraries
    from src.io_utils import validate_submission_frame
    from src.metric import smiles_to_inchikey14

    queries = pd.DataFrame(
        {
            "molecule_id": ["m1"],
            "precursor_mz": [109.0648],
            "adduct": ["[M+H]+"],
            "peaks": [[[77.039, 0.4], [91.054, 0.6], [108.057, 1.0]]],
        }
    )
    lib = pd.DataFrame(
        {
            "normalized_smiles": ["Cc1cccc(O)c1"],
            "precursor_mz": [109.0648],
            "adduct": ["[M+H]+"],
            "peaks": [[[77.039, 0.35], [91.054, 0.55], [108.057, 1.0]]],
            "molecular_formula": ["C7H8O"],
        }
    )
    extras = ["OCc1ccccc1", "COc1ccccc1", "Cc1ccccc1O", "Cc1ccc(O)cc1"]
    pred = ranked_from_libraries(
        queries, [lib], {}, k=25, query_id="molecule_id", extra_smiles=extras
    )
    out = validate_submission_frame(pred, "molecule_id", "smiles")
    parts = parse_ranked_smiles(out.iloc[0]["smiles"], k=30)
    assert 1 <= len(parts) <= 25
    keys = {smiles_to_inchikey14(s) for s in parts}
    assert smiles_to_inchikey14("Cc1ccccc1O") in keys


def test_notebook_in_library_mrr_and_shape(monkeypatch):
    _ensure_fixture()
    from legacy.notebooks import submission_baseline as nb
    from src import io_utils

    monkeypatch.setattr(nb, "find_train", lambda root=None: FIXTURE / "train.parquet")
    monkeypatch.setattr(io_utils, "find_train", lambda root=None: FIXTURE / "train.parquet")
    monkeypatch.setattr(io_utils, "find_test", lambda root=None: FIXTURE / "test.parquet")
    monkeypatch.setattr(
        io_utils, "find_sample_submission", lambda root=None: FIXTURE / "sample_submission.csv"
    )

    out = nb.main()
    assert out.exists()
    pred = read_table(out)
    assert list(pred.columns[:2]) == ["molecule_id", "smiles"]
    assert pred["molecule_id"].nunique() == len(pred)
    for cell in pred["smiles"]:
        parts = parse_ranked_smiles(cell, k=30)
        assert 1 <= len(parts) <= 25
    labels = read_table(FIXTURE / "labels.csv").rename(columns={"smiles": "true_smiles"})
    merged = labels.merge(pred, on="molecule_id")
    pred_lists = [parse_ranked_smiles(x, k=25) for x in merged["smiles"]]
    assert mrr_at_k(pred_lists, merged["true_smiles"].tolist(), k=25) == 1.0
