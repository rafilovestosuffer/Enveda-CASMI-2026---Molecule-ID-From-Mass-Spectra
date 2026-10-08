"""Public GNPS-shaped fixture (not Kaggle) ranks a known public compound."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from legacy.baseline import LibraryRanker
from src.metric import parse_ranked_smiles, smiles_to_inchikey14
from legacy.public_library import (
    concat_libraries,
    infer_adduct,
    merge_library_frames,
    parse_library_file,
    parse_mgf,
    records_to_frame,
    select_catalog_libraries,
)

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "tests" / "fixtures" / "public_library" / "demo_gnps_like.json"
MMV_MGF = ROOT / "data" / "external" / "gnps_mmv_positive.mgf"
CAFFEINE = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"


def test_gnps_shaped_fixture_parses():
    df = parse_library_file(FIXTURE)
    assert set(["smiles", "precursor_mz", "adduct"]).issubset(df.columns)
    assert len(df) == 4
    assert df["smiles"].astype(str).str.len().gt(0).all()
    assert df["precursor_mz"].notna().all()


def test_ranker_on_public_fixture_finds_caffeine():
    library = parse_library_file(FIXTURE)
    queries = pd.DataFrame(
        {
            "molecule_id": ["q_caf"],
            "precursor_mz": [195.0877],
            "adduct": ["[M+H]+"],
        }
    )
    pred = LibraryRanker(k=25).fit(library).predict(queries)
    ranked = parse_ranked_smiles(pred.iloc[0]["smiles"], k=25)
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(CAFFEINE)
    assert 1 <= len(ranked) <= 25


def test_infer_adduct_from_gnps_name_suffix():
    assert infer_adduct({"NAME": "Example compound M+H", "IONMODE": "Positive"}) == "[M+H]+"


def test_concat_libraries_unifies_smiles_header():
    lib = parse_library_file(FIXTURE)
    trainish = pd.DataFrame(
        {
            "normalized_smiles": ["CCO"],
            "precursor_mz": [47.049],
            "adduct": ["[M+H]+"],
        }
    )
    out = concat_libraries([trainish, lib])
    assert "normalized_smiles" in out.columns
    assert "precursor_mz" in out.columns
    assert len(out) == 1 + len(lib)
    assert "peaks" in out.columns
    n_with_peaks = int(
        out["peaks"].map(
            lambda p: 0 if p is None or (isinstance(p, float) and p != p) else len(p)
        ).gt(0).sum()
    )
    assert n_with_peaks >= len(lib)


def test_mgf_parser_requires_smiles():
    text = """
BEGIN IONS
PEPMASS=100.0
NAME=No structure M+H
END IONS
BEGIN IONS
PEPMASS=195.0877
SMILES=CN1C=NC2=C1C(=O)N(C(=O)N2C)C
NAME=Caffeine M+H
SPECTRUMID=DEMO1
138.0 100
END IONS
"""
    df = records_to_frame(parse_mgf(text, source="demo"))
    assert len(df) == 1
    assert smiles_to_inchikey14(df.iloc[0]["smiles"]) == smiles_to_inchikey14(CAFFEINE)


@pytest.mark.skipif(not MMV_MGF.exists(), reason="GNPS MMV slice not fetched")
def test_fetched_mmv_parses_with_smiles_counts_only():
    df = parse_library_file(MMV_MGF)
    assert not df.empty
    assert "smiles" in df.columns
    assert int(df["smiles"].astype(str).str.strip().ne("").sum()) >= 1
    assert int(df["precursor_mz"].notna().sum()) >= 1


def test_catalog_skips_import_nist_and_full_dump():
    catalog = [
        {"library": "MMV_POSITIVE", "type": "GNPS"},
        {"library": "MMV_NEGATIVE", "type": "GNPS"},
        {"library": "MassBank", "type": "IMPORT"},
        {"library": "GNPS-NIST14-MATCHES", "type": "GNPS"},
        {"library": "GNPS-LIBRARY", "type": "GNPS"},
        {"library": "ALL_GNPS", "type": "GNPS"},
        {"library": "SOME-PROP", "type": "GNPS-PROPOGATED"},
    ]
    names = select_catalog_libraries(catalog, requested=["MMV_POSITIVE", "MassBank", "GNPS-LIBRARY"])
    # GNPS-LIBRARY is opt-in when explicitly requested; IMPORT / NIST / ALL stay out.
    assert names == ["MMV_POSITIVE", "GNPS-LIBRARY"]
    defaulted = select_catalog_libraries(catalog, include_extra=False)
    assert "MMV_POSITIVE" in defaulted
    assert "MMV_NEGATIVE" in defaulted
    assert "GNPS-NIST14-MATCHES" not in defaulted
    assert "GNPS-LIBRARY" not in defaulted
    assert "MassBank" not in defaulted
    assert "ALL_GNPS" not in defaulted


def test_merge_library_frames_keeps_counts():
    a = records_to_frame(
        parse_mgf(
            """
BEGIN IONS
PEPMASS=195.0877
SMILES=CN1C=NC2=C1C(=O)N(C(=O)N2C)C
SPECTRUMID=A1
NAME=Caffeine M+H
138.0 100
END IONS
""",
            source="a",
        )
    )
    b = records_to_frame(
        parse_mgf(
            """
BEGIN IONS
PEPMASS=181.0707
SMILES=C(C1C(C(C(C(O1)O)O)O)O)O
SPECTRUMID=B1
NAME=Glucose M+H
85.0 100
END IONS
BEGIN IONS
PEPMASS=195.0877
SMILES=CN1C=NC2=C1C(=O)N(C(=O)N2C)C
SPECTRUMID=A1
NAME=Caffeine duplicate id
138.0 50
END IONS
""",
            source="b",
        )
    )
    out = merge_library_frames([a, b])
    assert len(out) == 2
    assert int(out["precursor_mz"].notna().sum()) == 2

