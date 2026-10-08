"""H02 fill: empty without candidates; fingerprint rank when a pool exists."""

from legacy.denovo import fill_slots, propose_smiles
from src.metric import smiles_to_inchikey14


def test_propose_smiles_is_empty():
    assert propose_smiles("C8H10N4O2", fingerprint=None, k=25) == []


def test_fill_slots_keeps_prefix_only():
    prefix = ["CCO", "CCCO"]
    assert fill_slots(prefix, "C2H6O", k=25) == prefix


def test_propose_smiles_ranks_held_out_isomer_above_decoy():
    true = "Cc1ccccc1O"
    neighbor = "Cc1cccc(O)c1"
    decoy = "OCc1ccccc1"
    ranked = propose_smiles(
        "C7H8O",
        k=25,
        candidates=[decoy, true, neighbor],
        neighbor_smiles=[neighbor],
    )
    assert smiles_to_inchikey14(ranked[0]) == smiles_to_inchikey14(neighbor)
    assert ranked.index(true) < ranked.index(decoy)
