"""Deduped library loader. Uses the casmi_like fixture only."""

from __future__ import annotations

from pathlib import Path

from src.io_utils import parquet_column_names
from legacy.library_sample import choose_spectrum_ids, load_deduped_library, read_library_meta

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


def test_choose_one_row_per_key():
    import pandas as pd

    meta = pd.DataFrame(
        {
            "inchikey14": ["AAAA", "AAAA", "BBBB"],
            "spectrum_id": ["s2", "s1", "s3"],
            "num_peaks": [3, 9, 1],
        }
    )
    keep = choose_spectrum_ids(
        meta, key_col="inchikey14", row_id_col="spectrum_id", n_peaks_col="num_peaks"
    )
    assert keep == ["s1", "s3"]


def test_dedupe_casmi_like_train_has_peaks_and_smiles():
    _ensure_fixture()
    names = parquet_column_names(FIXTURE / "train.parquet")
    assert "inchikey14" in names or "normalized_smiles" in names
    lib = load_deduped_library(FIXTURE / "train.parquet")
    assert not lib.empty
    assert "normalized_smiles" in lib.columns or "smiles" in lib.columns
    meta = read_library_meta(FIXTURE / "train.parquet")
    if "inchikey14" in meta.columns:
        assert len(lib) <= meta["inchikey14"].nunique()
