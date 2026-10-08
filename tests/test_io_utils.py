"""Path discovery, parquet schema-only inspect, and official column mapping."""

from __future__ import annotations

from pathlib import Path

from src.io_utils import (
    COMPETITION_INPUT_DIR_NAMES,
    discover_column_map,
    find_data_dirs,
    find_test,
    find_train,
    parquet_column_names,
    read_ranking_table,
    table_column_names,
    usecols_for_role,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "casmi_like"

EXPECTED_TEST_COLS = {
    "molecule_id",
    "spectrum_id",
    "ms2_mzs",
    "ms2_normalized_intensities",
    "base_peak_intensity",
    "adduct",
    "ionization_mode",
    "instrument_type",
    "precursor_mz",
    "collision_energy_ev",
    "collision_energy_orig",
    "collision_energy_orig_units",
}
EXPECTED_TRAIN_EXTRA = {
    "normalized_smiles",
    "inchikey",
    "inchikey14",
    "molecular_formula",
    "ingest_lib",
    "adduct_orig",
    "precursor_error_ppm",
    "num_peaks",
}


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


def test_casmi_like_parquet_headers_match_data_page():
    _ensure_fixture()
    train_cols = set(parquet_column_names(FIXTURE / "train.parquet"))
    test_cols = set(parquet_column_names(FIXTURE / "test.parquet"))
    assert EXPECTED_TEST_COLS <= test_cols
    assert EXPECTED_TEST_COLS <= train_cols
    assert EXPECTED_TRAIN_EXTRA <= train_cols
    assert "normalized_smiles" not in test_cols


def test_ranking_read_includes_peak_arrays_when_present():
    _ensure_fixture()
    lib = read_ranking_table(FIXTURE / "train.parquet", role="library")
    assert "ms2_mzs" in lib.columns
    assert "ms2_normalized_intensities" in lib.columns
    assert "normalized_smiles" in lib.columns
    assert "precursor_mz" in lib.columns
    q = read_ranking_table(FIXTURE / "test.parquet", role="query")
    assert "ms2_mzs" in q.columns
    assert "ms2_normalized_intensities" in q.columns
    assert "normalized_smiles" not in q.columns
    assert "precursor_mz" in q.columns


def test_usecols_query_excludes_labels():
    available = sorted(EXPECTED_TEST_COLS | EXPECTED_TRAIN_EXTRA)
    cols = usecols_for_role(available, role="query")
    assert "normalized_smiles" not in cols
    assert "molecule_id" in cols
    assert "precursor_mz" in cols
    assert "ms2_mzs" in cols
    assert "ms2_normalized_intensities" in cols


def test_find_train_prefers_real_raw_then_casmi_like():
    _ensure_fixture()
    found = find_train(ROOT)
    assert found is not None
    assert found.name == "train.parquet"
    from src.io_utils import is_readable_table

    raw = ROOT / "data" / "raw" / "train.parquet"
    if raw.exists() and is_readable_table(raw):
        assert found == raw
    else:
        assert "casmi_like" in found.parts


def test_find_test_prefers_casmi_like_parquet():
    _ensure_fixture()
    found = find_test(ROOT)
    assert found is not None
    assert found.name == "test.parquet"


def test_kaggle_slug_candidates_listed_first():
    dirs = find_data_dirs(ROOT)
    names = {p.name for p in dirs}
    assert "enveda-CASMI26-molecule-id-mass-spectra" in COMPETITION_INPUT_DIR_NAMES
    assert "casmi_like" in names


def test_discover_column_map_from_names_only():
    mapping = discover_column_map(
        ["molecule_id", "normalized_smiles", "precursor_mz", "adduct", "collision_energy_ev"]
    )
    assert mapping["id"] == "molecule_id"
    assert mapping["smiles"] == "normalized_smiles"
    assert mapping["precursor_mz"] == "precursor_mz"
    assert mapping["adduct"] == "adduct"
    assert mapping["collision_energy"] == "collision_energy_ev"


def test_inspect_schema_omits_values():
    _ensure_fixture()
    from scripts.inspect_schema import format_report, inspect_path

    report = format_report(inspect_path(FIXTURE / "train.parquet"))
    assert "n_rows:" in report
    assert "normalized_smiles" in report
    assert "CCO" not in report
    assert "values: omitted" in report
    names = table_column_names(FIXTURE / "train.parquet")
    assert "ms2_mzs" in names
