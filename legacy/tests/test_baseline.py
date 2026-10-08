"""LibraryRanker: in-library MRR@25 == 1.0 on the synthetic CASMI-like fixture."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from legacy.baseline import LibraryRanker, nearest_mass_rank, pad_list
from src.io_utils import (
    discover_columns,
    drop_label_columns,
    read_ranking_table,
    read_table,
    validate_submission_frame,
)
from src.metric import mrr_at_k, parse_ranked_smiles, reciprocal_rank

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "casmi_like"


def _ensure_fixture() -> None:
    train = FIXTURE / "train.parquet"
    if not train.exists():
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "casmi_like_build", FIXTURE / "build.py"
        )
        mod = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(mod)
        mod.build(FIXTURE)


def test_library_ranker_in_library_mrr_is_one():
    _ensure_fixture()
    train = read_ranking_table(FIXTURE / "train.parquet", role="library")
    test = read_ranking_table(FIXTURE / "test.parquet", role="query")
    labels = read_table(FIXTURE / "labels.csv")
    ranker = LibraryRanker(k=25)
    ranker.fit(train)
    pred = ranker.predict(test)
    assert pred["molecule_id"].nunique() == len(pred)
    assert len(pred) == len(labels)
    merged = labels.rename(columns={"smiles": "true_smiles"}).merge(pred, on="molecule_id")
    pred_lists = [parse_ranked_smiles(x, k=25) for x in merged["smiles"]]
    true_list = merged["true_smiles"].astype(str).tolist()
    score = mrr_at_k(pred_lists, true_list, k=25)
    assert score == 1.0
    for preds, true in zip(pred_lists, true_list):
        assert reciprocal_rank(preds, true, k=25) == 1.0
        assert len(preds) == 25


def test_predict_ignores_query_label_columns():
    _ensure_fixture()
    train = read_ranking_table(FIXTURE / "train.parquet", role="library")
    test = read_ranking_table(FIXTURE / "test.parquet", role="query")
    poisoned = test.copy()
    poisoned["normalized_smiles"] = "C"
    poisoned["smiles"] = "C"
    ranker = LibraryRanker(k=25)
    ranker.fit(train)
    pred = ranker.predict(poisoned)
    labels = read_table(FIXTURE / "labels.csv").rename(columns={"smiles": "true_smiles"})
    merged = labels.merge(pred, on="molecule_id")
    pred_lists = [parse_ranked_smiles(x, k=25) for x in merged["smiles"]]
    assert mrr_at_k(pred_lists, merged["true_smiles"].tolist(), k=25) == 1.0


def test_aggregates_multiple_spectra_to_one_row():
    _ensure_fixture()
    train = read_ranking_table(FIXTURE / "train.parquet", role="library")
    test = read_ranking_table(FIXTURE / "test.parquet", role="query")
    assert test.groupby("molecule_id").size().min() >= 2
    pred = LibraryRanker(k=25).fit(train).predict(test)
    assert len(pred) == test["molecule_id"].nunique()


def test_drop_label_columns_keeps_features():
    df = pd.DataFrame(
        {
            "molecule_id": ["a"],
            "precursor_mz": [1.0],
            "adduct": ["[M+H]+"],
            "normalized_smiles": ["CCO"],
            "inchikey14": ["ABCDEFGHIJKLMN"],
        }
    )
    out = drop_label_columns(df, id_col="molecule_id")
    assert "normalized_smiles" not in out.columns
    assert "inchikey14" not in out.columns
    assert "precursor_mz" in out.columns


def test_nearest_mass_prefers_closer_precursor():
    lib = pd.DataFrame(
        {
            "molecule_id": ["a", "b"],
            "normalized_smiles": ["CCO", "CCCO"],
            "precursor_mz": [47.049, 61.065],
        }
    )
    ranked = nearest_mass_rank(47.049, lib, "normalized_smiles", "precursor_mz", k=25)
    assert reciprocal_rank(ranked, "CCO", k=25) == 1.0


def test_formula_rerank_beats_closer_wrong_formula():
    """Caffeine farther in m/z but matching H01 formula beats ethanol."""
    lib = pd.DataFrame(
        {
            "molecule_id": ["hit", "decoy"],
            "normalized_smiles": [
                "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
                "CCO",
            ],
            "precursor_mz": [195.20, 195.09],
            "adduct": ["[M+H]+", "[M+H]+"],
        }
    )
    queries = pd.DataFrame(
        {
            "molecule_id": ["q"],
            "precursor_mz": [195.0881],
            "adduct": ["[M+H]+"],
        }
    )
    pred = LibraryRanker(k=25, window_da=1.0).fit(lib).predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    caf = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
    assert reciprocal_rank(ranked, caf, k=25) == 1.0


def test_pad_list_length():
    assert len(pad_list(["CCO"], k=25)) == 25


def test_validate_submission_caps_at_25():
    cell = ";".join(["C"] + [f"{'C' * n}" for n in range(2, 40)])
    df = pd.DataFrame({"molecule_id": ["x"], "smiles": [cell]})
    out = validate_submission_frame(df, "molecule_id", "smiles")
    assert len(parse_ranked_smiles(out.iloc[0]["smiles"], k=30)) == 25


def test_discover_normalized_smiles():
    df = pd.DataFrame({"molecule_id": ["a"], "normalized_smiles": ["CCO"], "precursor_mz": [1.0]})
    cols = discover_columns(df)
    assert cols["smiles"] == "normalized_smiles"
    assert cols["id"] == "molecule_id"
    assert cols["precursor_mz"] == "precursor_mz"
