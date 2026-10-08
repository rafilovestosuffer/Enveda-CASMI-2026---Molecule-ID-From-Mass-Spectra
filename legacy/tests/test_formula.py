"""H01 formula enumerator on invented public-chemistry m/z (not competition data)."""

from __future__ import annotations

from legacy.formula import (
    PROTON_MASS,
    formula_from_smiles,
    formula_mass,
    formulas_from_precursor,
    parse_formula,
    precursor_to_neutral,
)

# Invented precursor m/z (public exact masses, offset by ~2 ppm). Not from Kaggle.
GLUCOSE_SMILES = "C(C1C(C(C(C(O1)O)O)O)O)O"
CAFFEINE_SMILES = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
CHRYSIN_SMILES = "O=c1cc(-c2ccccc2)oc2cc(O)cc(O)c12"
CHLOROPHENOL_SMILES = "Oc1ccc(Cl)cc1"
FLUOROBENZENE_SMILES = "Fc1ccccc1"

GLUCOSE_MZ_MH = 181.0712  # true [M+H]+ is ~181.07066
CAFFEINE_MZ_MH = 195.0881  # true [M+H]+ is ~195.08765
CHRYSIN_MZ_MH = 255.0658  # true [M+H]+ is ~255.06519
CHRYSIN_MZ_MMH = 253.0510  # invented [M-H]- near 253.0509
CHLOROPHENOL_MZ_MMH = 126.9958  # true [M-H]- ~126.99562
FLUOROBENZENE_MZ_MH = 97.0450  # true [M+H]+ ~97.04480


def test_glucose_formula_from_invented_mh():
    hits = formulas_from_precursor(GLUCOSE_MZ_MH, "[M+H]+", ppm=10.0, max_results=15)
    assert hits, "expected CHNOPS hits for invented glucose m/z"
    assert hits[0].formula == "C6H12O6"
    assert hits[0].ppm_error < 10.0
    assert hits[0].senior_ok
    assert hits[0].n_rule_ok
    assert hits[0].rdbe >= 0
    assert formula_from_smiles(GLUCOSE_SMILES) == "C6H12O6"


def test_caffeine_formula_from_invented_mh():
    hits = formulas_from_precursor(CAFFEINE_MZ_MH, "[M+H]+", ppm=10.0, max_results=15)
    assert hits[0].formula == "C8H10N4O2"
    assert formula_from_smiles(CAFFEINE_SMILES) == "C8H10N4O2"


def test_chrysin_formula_from_invented_mh():
    hits = formulas_from_precursor(CHRYSIN_MZ_MH, "[M+H]+", ppm=10.0, max_results=15)
    assert hits[0].formula == "C15H10O4"
    assert formula_from_smiles(CHRYSIN_SMILES) == "C15H10O4"


def test_chrysin_formula_from_invented_neg():
    hits = formulas_from_precursor(CHRYSIN_MZ_MMH, "[M-H]-", ppm=10.0, max_results=15)
    assert hits[0].formula == "C15H10O4"


def test_adduct_alias_m_plus_h():
    a = formulas_from_precursor(CAFFEINE_MZ_MH, "M+H", ppm=10.0, max_results=5)
    b = formulas_from_precursor(CAFFEINE_MZ_MH, "[M+H]+", ppm=10.0, max_results=5)
    assert a and b
    assert a[0].formula == b[0].formula == "C8H10N4O2"


def test_unknown_adduct_returns_empty():
    assert formulas_from_precursor(195.0881, "[M+banana]+") == []


def test_neutral_mass_roundtrip_glucose():
    counts = parse_formula("C6H12O6")
    assert counts is not None
    exact = formula_mass(counts)
    mz = exact + PROTON_MASS
    recovered = precursor_to_neutral(mz, "[M+H]+")
    assert recovered is not None
    assert abs(recovered - exact) < 1e-8


def test_rank_prefers_mass_then_heuristics():
    hits = formulas_from_precursor(CAFFEINE_MZ_MH, "[M+H]+", ppm=10.0, max_results=15)
    assert hits
    top = hits[0]
    assert top.formula == "C8H10N4O2"
    assert top.senior_ok and top.n_rule_ok and top.rdbe >= 0


def test_chlorophenol_formula_from_invented_mmh():
    hits = formulas_from_precursor(CHLOROPHENOL_MZ_MMH, "[M-H]-", ppm=10.0, max_results=15)
    assert hits
    formulas = [h.formula for h in hits]
    assert "C6H5ClO" in formulas
    assert formula_from_smiles(CHLOROPHENOL_SMILES) == "C6H5ClO"
    assert parse_formula("C6H5ClO") is not None


def test_fluorobenzene_formula_from_invented_mh():
    hits = formulas_from_precursor(FLUOROBENZENE_MZ_MH, "[M+H]+", ppm=10.0, max_results=15)
    assert hits
    formulas = [h.formula for h in hits]
    assert "C6H5F" in formulas
    assert formula_from_smiles(FLUOROBENZENE_SMILES) == "C6H5F"
