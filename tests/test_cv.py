"""Molecule-level freeze helpers. No competition spectra."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.cv import assert_no_key_leak, build_cv_payload, molecule_table, _holdout_keys
from src.io_utils import read_freeze_columns
from src.metric import smiles_to_inchikey14

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_train.csv"


def test_molecule_table_collapses_duplicate_rows():
    df = pd.read_csv(FIXTURE)
    mols = molecule_table(df, "molecule_id", "smiles")
    ethanol = smiles_to_inchikey14("CCO")
    row = mols.loc[mols["inchikey14"] == ethanol].iloc[0]
    assert row["n_rows"] == 2
    assert row["ids"] == ["mol_ethanol_a", "mol_ethanol_b"]
    assert len(mols) == df["smiles"].map(smiles_to_inchikey14).nunique()


def test_holdout_prefers_singleton_scaffolds_and_is_deterministic():
    df = pd.read_csv(FIXTURE)
    mols = molecule_table(df, "molecule_id", "smiles")
    a = _holdout_keys(mols, 0.15, 17)
    b = _holdout_keys(mols, 0.15, 17)
    assert a == b
    assert a
    assert set(a).issubset(set(mols["inchikey14"]))


def test_build_cv_payload_no_leak_matches_fixture_holdout():
    df = pd.read_csv(FIXTURE)
    payload = build_cv_payload(
        df,
        id_col="molecule_id",
        smiles_col="smiles",
        n_folds=5,
        novel_holdout_frac=0.15,
        seed=17,
        source="synthetic_fixture:tests/fixtures/synthetic_train.csv",
    )
    assert_no_key_leak(payload)
    assert payload["n_rows"] == 25
    assert payload["n_molecules"] == 23
    assert payload["novel_holdout_inchikey14"] == [
        "JUJWROOIHBZHMG",
        "RAXXELZNTBOGNW",
        "SIKJAQJRHWYJAI",
    ]
    assert payload["novel_holdout_ids"] == [
        "mol_pyridine",
        "mol_imidazole",
        "mol_indole",
    ]


def test_read_freeze_columns_skips_unused_headers(tmp_path: Path):
    path = tmp_path / "tiny.csv"
    path.write_text(
        "molecule_id,normalized_smiles,inchikey14,ms2_mzs\n"
        "m1,CCO,LFQSCWFLJHTTHZ,1 2 3\n",
        encoding="utf-8",
    )
    df, cols = read_freeze_columns(path)
    assert "ms2_mzs" not in df.columns
    assert cols["id"] == "molecule_id"
    assert cols["smiles"] == "normalized_smiles"
    assert cols["inchikey14"] == "inchikey14"


def test_confirm_refuses_synthetic_fixture(tmp_path: Path):
    from scripts.freeze_cv import _refuse_non_real_confirm

    with pytest.raises(SystemExit):
        _refuse_non_real_confirm(
            {"source": "synthetic_fixture:tests/fixtures/synthetic_train.csv"}
        )
    _refuse_non_real_confirm({"source": "real_train:data/raw/train.parquet"})
