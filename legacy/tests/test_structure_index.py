"""Formula → isomer index: parse, cap, load-missing, novel recovery via ChEBI-like SDF."""

from __future__ import annotations

import gzip
from pathlib import Path

import pandas as pd

from legacy.formula import formula_from_smiles
from src.metric import smiles_to_inchikey14
from legacy.structure_index import (
    build_structure_index,
    find_structure_index_path,
    load_structure_index,
    load_structure_index_for_notebook,
    save_structure_index,
    structure_index_from_rows,
    structure_index_from_sdf,
    write_sdf,
)

# Public chemistry only (not competition molecules).
CAFFEINE = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
GLUCOSE = "OC[C@H]1O[C@H](O)[C@H](O)[C@@H](O)[C@@H]1O"
CHRYSIN = "O=c1cc(-c2ccccc2)oc2cc(O)cc(O)c12"
O_CRESOL = "Cc1ccccc1O"
M_CRESOL = "Cc1cccc(O)c1"
P_CRESOL = "Cc1ccc(O)cc1"
CHLOROPHENOL = "Oc1ccc(Cl)cc1"


def test_build_index_groups_by_canonical_formula():
    idx = build_structure_index([O_CRESOL, M_CRESOL, CAFFEINE, GLUCOSE, CHRYSIN])
    form = formula_from_smiles(O_CRESOL)
    assert form == "C7H8O"
    hits = idx.lookup(form)
    keys = {smiles_to_inchikey14(s) for s in hits}
    assert smiles_to_inchikey14(O_CRESOL) in keys
    assert smiles_to_inchikey14(M_CRESOL) in keys
    assert smiles_to_inchikey14(CAFFEINE) not in keys
    assert idx.n_formulas >= 3
    assert idx.n_compounds >= 5


def test_build_index_keeps_chlorophenol_formula():
    idx = build_structure_index([CHLOROPHENOL, CAFFEINE])
    form = formula_from_smiles(CHLOROPHENOL)
    assert form == "C6H5ClO"
    keys = {smiles_to_inchikey14(s) for s in idx.lookup(form)}
    assert smiles_to_inchikey14(CHLOROPHENOL) in keys


def test_cap_per_formula():
    smiles = [f"{'C' * (i + 1)}" for i in range(80)]
    idx = structure_index_from_rows((("CX", s) for s in smiles), max_per_formula=64)
    assert len(idx.lookup("CX")) == 64


def test_dedup_by_inchikey14():
    idx = build_structure_index([CAFFEINE, "Cn1c(=O)n(C)c(=O)c2c1ncn2C", M_CRESOL])
    form = formula_from_smiles(CAFFEINE)
    hits = idx.lookup(form)
    keys = [smiles_to_inchikey14(s) for s in hits]
    assert len(keys) == len(set(keys))
    assert smiles_to_inchikey14(CAFFEINE) in keys


def test_empty_formula_set_does_not_dump_index():
    idx = build_structure_index([CAFFEINE, O_CRESOL, GLUCOSE])
    assert idx.smiles_for_formulas([]) == []
    assert idx.smiles_for_formulas(None) == []


def test_load_missing_returns_none(tmp_path: Path):
    assert load_structure_index(tmp_path / "nope.parquet") is None
    assert load_structure_index(None) is None


def test_save_load_parquet_roundtrip(tmp_path: Path):
    idx = build_structure_index([CAFFEINE, O_CRESOL, M_CRESOL, GLUCOSE])
    path = tmp_path / "formula_isomers.parquet"
    n = save_structure_index(idx, path)
    assert n == idx.n_compounds
    loaded = load_structure_index(path)
    assert loaded is not None
    assert loaded.n_compounds == idx.n_compounds
    assert loaded.n_formulas == idx.n_formulas
    assert smiles_to_inchikey14(CAFFEINE) in {
        smiles_to_inchikey14(s) for s in loaded.lookup(formula_from_smiles(CAFFEINE))
    }


def test_sdf_and_gz_parse(tmp_path: Path):
    sdf = tmp_path / "demo.sdf"
    written = write_sdf(sdf, [CAFFEINE, GLUCOSE, CHRYSIN, O_CRESOL])
    assert written == 4
    idx = structure_index_from_sdf(sdf)
    assert idx.n_compounds >= 3
    assert smiles_to_inchikey14(CAFFEINE) in {
        smiles_to_inchikey14(s) for s in idx.lookup(formula_from_smiles(CAFFEINE))
    }
    gz = tmp_path / "demo.sdf.gz"
    gz.write_bytes(gzip.compress(sdf.read_bytes()))
    idx_gz = structure_index_from_sdf(gz)
    assert idx_gz.n_compounds == idx.n_compounds


def test_find_index_prefers_named_parquet(tmp_path: Path):
    ext = tmp_path / "data" / "external"
    ext.mkdir(parents=True)
    idx = build_structure_index([CAFFEINE])
    save_structure_index(idx, ext / "formula_isomers.parquet")
    found = find_structure_index_path(tmp_path)
    assert found is not None
    assert found.name == "formula_isomers.parquet"


def test_find_index_ignores_chebi_uncapped_side_folder(tmp_path: Path):
    """Alphabetical rglob must not pick chebi_uncapped over the live keep file."""
    ext = tmp_path / "data" / "external"
    side = ext / "chebi_uncapped"
    side.mkdir(parents=True)
    keep = build_structure_index([CAFFEINE, GLUCOSE])
    dump = build_structure_index([CAFFEINE, GLUCOSE, CHRYSIN, O_CRESOL])
    save_structure_index(keep, ext / "formula_isomers.parquet")
    save_structure_index(dump, side / "formula_isomers.parquet")
    found = find_structure_index_path(tmp_path)
    assert found is not None
    assert found.resolve() == (ext / "formula_isomers.parquet").resolve()
    loaded = load_structure_index(found)
    assert loaded is not None
    assert loaded.n_compounds == keep.n_compounds


def test_notebook_loader_missing_is_none(tmp_path: Path):
    (tmp_path / "data" / "external").mkdir(parents=True)
    assert load_structure_index_for_notebook(tmp_path) is None


def test_lite_source_is_chebi_lite_not_full():
    from legacy.scripts.build_structure_index import SOURCES

    assert "lite" in SOURCES
    assert SOURCES["lite"]["filename"] == "chebi_lite.sdf.gz"
    assert "3_stars" not in SOURCES["lite"]["url"]
    assert SOURCES["full"]["filename"] == "chebi.sdf.gz"
    assert SOURCES["lite3star"]["filename"] == "chebi_lite_3_stars.sdf.gz"


def test_build_script_local_sdf(tmp_path: Path):
    from legacy.scripts.build_structure_index import main as build_main

    sdf = tmp_path / "slice.sdf"
    write_sdf(sdf, [CAFFEINE, GLUCOSE, CHRYSIN, O_CRESOL, M_CRESOL, P_CRESOL])
    out = tmp_path / "out"
    rc = build_main(["--input", str(sdf), "--out-dir", str(out), "--max-compounds", "20"])
    assert rc == 0
    parquet = out / "formula_isomers.parquet"
    meta = out / "STRUCTURE_SOURCE.json"
    assert parquet.is_file()
    assert meta.is_file()
    loaded = load_structure_index(parquet)
    assert loaded is not None
    assert loaded.n_compounds >= 5
    text = meta.read_text(encoding="utf-8")
    assert "CC BY 4.0" in text
    assert "CN1C" not in text  # no SMILES dumped into metadata


def test_notebook_structure_index_fill_without_extras():
    from legacy.notebooks.submission_baseline import ranked_from_libraries
    from src.io_utils import validate_submission_frame
    from src.metric import parse_ranked_smiles, smiles_to_inchikey14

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
            "normalized_smiles": [M_CRESOL],
            "precursor_mz": [109.0648],
            "adduct": ["[M+H]+"],
            "peaks": [[[77.039, 0.35], [91.054, 0.55], [108.057, 1.0]]],
            "molecular_formula": ["C7H8O"],
        }
    )
    sindex = build_structure_index([O_CRESOL, P_CRESOL, "OCc1ccccc1", "COc1ccccc1", CAFFEINE])
    pred = ranked_from_libraries(
        queries, [lib], {}, k=25, query_id="molecule_id", structure_index=sindex
    )
    out = validate_submission_frame(pred, "molecule_id", "smiles")
    parts = parse_ranked_smiles(out.iloc[0]["smiles"], k=30)
    assert 1 <= len(parts) <= 25
    keys = {smiles_to_inchikey14(s) for s in parts}
    assert smiles_to_inchikey14(O_CRESOL) in keys
