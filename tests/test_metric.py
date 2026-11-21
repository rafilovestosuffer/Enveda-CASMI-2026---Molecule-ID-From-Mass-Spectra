"""Local MRR@25 / InChIKey14 harness tests on synthetic molecules only."""

from src.metric import (
    mrr_at_k,
    parse_ranked_smiles,
    reciprocal_rank,
    smiles_to_inchikey14,
)


def test_inchikey14_length_and_ethanol():
    key = smiles_to_inchikey14("CCO")
    assert key is not None
    assert len(key) == 14
    assert key == smiles_to_inchikey14("CCO")


def test_stereo_ignored_in_inchikey14():
    l_key = smiles_to_inchikey14("C[C@H](O)C(=O)O")
    d_key = smiles_to_inchikey14("C[C@@H](O)C(=O)O")
    assert l_key is not None and d_key is not None
    assert l_key == d_key


def test_tautomers_share_inchikey14_after_canonicalization():
    keto = smiles_to_inchikey14("CC(=O)CC(=O)C")
    enol = smiles_to_inchikey14("CC(=O)C=C(O)C")
    assert keto is not None and enol is not None
    assert keto == enol


def test_different_molecules_differ():
    assert smiles_to_inchikey14("CCO") != smiles_to_inchikey14("CCCO")


def test_invalid_smiles_returns_none():
    assert smiles_to_inchikey14("not-a-molecule") is None
    assert smiles_to_inchikey14("") is None


def test_reciprocal_rank_positions():
    true = "CCO"
    assert reciprocal_rank(["CCO", "CCCO"], true) == 1.0
    assert reciprocal_rank(["CCCO", "CCO"], true) == 0.5
    assert abs(reciprocal_rank(["CCCO", "CCCCO", "CCO"], true) - (1.0 / 3.0)) < 1e-12
    assert reciprocal_rank(["CCCO"], true) == 0.0


def test_cap_at_k_and_semicolon_parse():
    parsed = parse_ranked_smiles("CCO;CCCO;CCCCO", k=2)
    assert parsed == ["CCO", "CCCO"]
    true = "CCCCO"
    assert reciprocal_rank(parsed, true, k=2) == 0.0


def test_mrr_mean():
    preds = [["CCO"], ["CCCO", "CCO"]]
    labels = ["CCO", "CCO"]
    assert abs(mrr_at_k(preds, labels) - 0.75) < 1e-12


def test_tautomer_counts_as_hit():
    assert reciprocal_rank(["CC(=O)C=C(O)C"], "CC(=O)CC(=O)C") == 1.0


def test_stereo_stripped_before_tautomer_canonicalisation():
    # Regression case of the published scorer (metric/casmi-mean-reciprocal-rank v13): the stereocentre pins the
    # enone double bond, so canonicalising before stripping gave two different InChIKey14 blocks.
    assert reciprocal_rank(["C=C(C)[C@@H]1CCC2CCC(=O)C=C2C1"], "C=C(C)C1CCC2CCC(=O)C=C2C1") == 1.0
