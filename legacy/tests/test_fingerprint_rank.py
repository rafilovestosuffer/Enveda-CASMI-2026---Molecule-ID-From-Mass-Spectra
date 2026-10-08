"""CSI:FingerID-lite: consensus FP ranks held-out isomers above decoys.

Public teaching-lab chemicals only. The true SMILES is **absent from the
spectral library** and **present in the formula-isomer structure index**.
A structural neighbor remains in the library so MS2 can vote a fingerprint.
Novel-holdout MRR stays 0.0 when the structure index is absent.
"""

from __future__ import annotations

import pandas as pd

from legacy.baseline import LibraryRanker
from legacy.denovo import fill_slots, propose_smiles
from legacy.fingerprint_rank import (
    consensus_fingerprint,
    fingerprint_vector,
    gather_candidates,
    rank_by_tanimoto,
    tanimoto,
    unique_smiles,
)
from legacy.formula import PROTON_MASS, formula_from_smiles, formula_mass, parse_formula
from src.metric import mrr_at_k, parse_ranked_smiles, reciprocal_rank, smiles_to_inchikey14
from legacy.structure_index import build_structure_index

# Held-out true, in-library neighbor, remaining same-formula decoys (true last).
# Different InChIKey14 within a group. Not competition molecules.
GROUPS: list[dict[str, object]] = [
    {
        "id": "xanthine",
        "true": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
        "neighbor": "Cn1cnc2c(c1=O)n(C)c(=O)n2C",
        "decoys": [
            "O=c1n(C)c(=O)n(C)c2n(C)cnc12",
            "CCn1c(=O)c2[nH]cnc2n(C)c1=O",
            "CCn1c(=O)[nH]c(=O)c2c1ncn2C",
            "CCn1cnc2c(=O)n(C)c(=O)[nH]c21",
            "CCn1c(=O)[nH]c2c(ncn2C)c1=O",
            "CCn1c(=O)n(C)c(=O)c2[nH]cnc21",
            "Cc1nc2c([nH]1)c(=O)n(C)c(=O)n2C",
            "CCn1c(=O)[nH]c2ncn(C)c2c1=O",
        ],
        "q_peaks": [[138.066, 1.0], [110.071, 0.5], [82.04, 0.25]],
        "n_peaks": [[138.066, 0.9], [110.071, 0.45], [82.04, 0.2], [67.03, 0.1]],
    },
    {
        "id": "cresol",
        "true": "Cc1ccccc1O",
        "neighbor": "Cc1cccc(O)c1",
        "decoys": [
            "Cc1ccc(O)cc1",
            "COc1ccccc1",
            "OCc1ccccc1",
            "O=C1C=CC=CCC1",
            "OC1C=CC=CC=C1",
            "C=C(C)c1ccco1",
            "CC1=CC=COC=C1",
        ],
        "q_peaks": [[77.039, 0.4], [91.054, 0.6], [108.057, 1.0]],
        "n_peaks": [[77.039, 0.35], [91.054, 0.55], [108.057, 1.0], [65.039, 0.15]],
    },
    {
        "id": "hba",
        "true": "O=C(O)c1ccccc1O",
        "neighbor": "O=C(O)c1cccc(O)c1",
        "decoys": [
            "O=C(O)c1ccc(O)cc1",
            "C1Oc2cccc(O)c2O1",
            "O=Cc1ccc(O)c(O)c1",
            "O=Cc1ccc(O)cc1O",
            "O=Cc1cc(O)cc(O)c1",
            "O=Cc1cccc(O)c1O",
            "Oc1ccc2c(c1)OCO2",
        ],
        "q_peaks": [[93.034, 0.5], [121.029, 1.0], [138.032, 0.3]],
        "n_peaks": [[93.034, 0.45], [121.029, 0.95], [138.032, 0.25]],
    },
    {
        "id": "aba",
        "true": "Nc1ccccc1C(=O)O",
        "neighbor": "Nc1cccc(C(=O)O)c1",
        "decoys": [
            "Nc1ccc(C(=O)O)cc1",
            "Cc1ccccc1[N+](=O)[O-]",
            "Cc1cccc([N+](=O)[O-])c1",
            "Cc1ccc([N+](=O)[O-])cc1",
            "O=C(NO)c1ccccc1",
            "O=[N+]([O-])Cc1ccccc1",
            "NC(=O)c1ccc(O)cc1",
        ],
        "q_peaks": [[92.050, 0.4], [120.044, 1.0], [137.048, 0.2]],
        "n_peaks": [[92.050, 0.35], [120.044, 0.9], [137.048, 0.18]],
    },
    {
        "id": "ethylphenol",
        "true": "CCc1ccccc1O",
        "neighbor": "CCc1cccc(O)c1",
        "decoys": [
            "CCc1ccc(O)cc1",
            "CCOc1ccccc1",
            "COc1ccc(C)cc1",
            "COCc1ccccc1",
            "CC(O)c1ccccc1",
            "OCCc1ccccc1",
            "Cc1cccc(O)c1C",
            "Cc1ccc(C)c(O)c1",
            "Cc1cccc(C)c1O",
            "COc1ccccc1C",
            "COc1cccc(C)c1",
        ],
        "q_peaks": [[77.039, 0.3], [107.049, 0.7], [122.073, 1.0]],
        "n_peaks": [[77.039, 0.28], [107.049, 0.65], [122.073, 1.0], [91.054, 0.12]],
    },
]


def _mh(formula: str) -> float:
    counts = parse_formula(formula)
    assert counts is not None
    return float(formula_mass(counts) + PROTON_MASS)


def _group_formula(group: dict[str, object]) -> str:
    form = formula_from_smiles(str(group["true"]))
    assert form
    return form


def _all_isomers(group: dict[str, object]) -> list[str]:
    decoys = [str(s) for s in group["decoys"]]  # type: ignore[index]
    return unique_smiles(decoys + [str(group["neighbor"]), str(group["true"])])


def _keys_distinct(smiles_list: list[str]) -> None:
    keys = [smiles_to_inchikey14(s) for s in smiles_list]
    assert all(keys)
    assert len(set(keys)) == len(keys)


def test_isomer_groups_are_formula_matched_and_distinct():
    for group in GROUPS:
        form = _group_formula(group)
        smiles = _all_isomers(group)
        _keys_distinct(smiles)
        for smi in smiles:
            assert formula_from_smiles(smi) == form
        assert smiles_to_inchikey14(str(group["true"])) != smiles_to_inchikey14(
            str(group["neighbor"])
        )


def test_tanimoto_ranks_true_above_distant_decoy():
    group = GROUPS[1]  # cresols vs benzyl alcohol / anisole
    true = str(group["true"])
    neigh = str(group["neighbor"])
    decoy = "OCc1ccccc1"
    ranked = rank_by_tanimoto([decoy, true, neigh], consensus_fingerprint([neigh]))
    assert ranked.index(true) < ranked.index(decoy)
    assert tanimoto(fingerprint_vector(true), fingerprint_vector(neigh)) > tanimoto(
        fingerprint_vector(decoy), fingerprint_vector(neigh)
    )


def test_propose_smiles_without_candidates_stays_empty():
    assert propose_smiles("C7H8O") == []


def test_fill_slots_prefix_then_fingerprint():
    prefix = ["CCO"]
    true = "Cc1ccccc1O"
    neigh = "Cc1cccc(O)c1"
    decoy = "OCc1ccccc1"
    out = fill_slots(
        prefix,
        "C7H8O",
        k=25,
        candidates=[decoy, true, neigh],
        neighbor_smiles=[neigh],
    )
    assert out[0] == "CCO"
    assert out.index(true) < out.index(decoy)
    assert len(out) <= 25


def _library_and_queries() -> tuple[pd.DataFrame, pd.DataFrame, list[str], list[str]]:
    lib_rows: list[dict] = []
    q_rows: list[dict] = []
    labels: list[str] = []
    isomer_smiles: list[str] = []
    for group in GROUPS:
        form = _group_formula(group)
        mz = _mh(form)
        gid = str(group["id"])
        neigh = str(group["neighbor"])
        true = str(group["true"])
        labels.append(true)
        decoys = [str(s) for s in group["decoys"]]  # type: ignore[index]
        # Distant decoys first, true last — gather-order without FP buries the answer.
        isomer_smiles.extend(decoys)
        isomer_smiles.append(true)
        lib_rows.append(
            {
                "molecule_id": f"lib_{gid}",
                "normalized_smiles": neigh,
                "precursor_mz": mz,
                "adduct": "[M+H]+",
                "peaks": group["n_peaks"],
                "molecular_formula": form,
            }
        )
        q_rows.append(
            {
                "molecule_id": f"q_{gid}",
                "precursor_mz": mz,
                "adduct": "[M+H]+",
                "peaks": group["q_peaks"],
            }
        )
    # Far distractors so the mz index is non-trivial but not in the query windows.
    for i, (smi, mz, form) in enumerate(
        (("CCO", 47.049141, "C2H6O"), ("CC(=O)C", 59.049141, "C3H6O"), ("c1ccccc1", 79.054227, "C6H6"))
    ):
        lib_rows.append(
            {
                "molecule_id": f"dist_{i}",
                "normalized_smiles": smi,
                "precursor_mz": mz,
                "adduct": "[M+H]+",
                "peaks": [[mz * 0.5, 1.0]],
                "molecular_formula": form,
            }
        )
    # Public-chemistry distractors with other formulas (caffeine / glucose / chrysin).
    isomer_smiles.extend(
        [
            "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
            "OC[C@H]1O[C@H](O)[C@H](O)[C@@H](O)[C@@H]1O",
            "O=c1cc(-c2ccccc2)oc2cc(O)cc(O)c12",
        ]
    )
    isomer_smiles = unique_smiles(isomer_smiles)
    return pd.DataFrame(lib_rows), pd.DataFrame(q_rows), labels, isomer_smiles


def _parse_pred(pred: pd.DataFrame) -> list[list[str]]:
    return [parse_ranked_smiles(x, k=25) for x in pred["smiles"]]


def test_gather_candidates_include_held_out_extra():
    lib, queries, labels, isomer_smiles = _library_and_queries()
    ranker = LibraryRanker(k=25, extra_smiles=isomer_smiles)
    ranker.fit(lib)
    row = queries.iloc[0]
    form = formula_from_smiles(labels[0])
    assert form
    cands = gather_candidates(
        index=ranker.index,
        query_formulas={form},
        query_mzs=[float(row["precursor_mz"])],
        query_adducts=[str(row["adduct"])],
        extra_smiles=isomer_smiles,
    )
    assert smiles_to_inchikey14(labels[0]) in {smiles_to_inchikey14(s) for s in cands}
    assert smiles_to_inchikey14(str(GROUPS[0]["neighbor"])) in {
        smiles_to_inchikey14(s) for s in cands
    }


def test_gather_candidates_from_structure_index_not_library():
    lib, queries, labels, isomer_smiles = _library_and_queries()
    sindex = build_structure_index(isomer_smiles)
    ranker = LibraryRanker(k=25)
    ranker.fit(lib)
    lib_keys = {smiles_to_inchikey14(str(s)) for s in ranker.index.smiles.tolist()}
    true_key = smiles_to_inchikey14(labels[0])
    assert true_key not in lib_keys
    form = formula_from_smiles(labels[0])
    assert form
    row = queries.iloc[0]
    cands = gather_candidates(
        index=ranker.index,
        query_formulas={form},
        query_mzs=[float(row["precursor_mz"])],
        query_adducts=[str(row["adduct"])],
        structure_index=sindex,
    )
    cand_keys = {smiles_to_inchikey14(s) for s in cands}
    assert true_key in cand_keys
    # Other-formula public chemistry (glucose / chrysin) must not leak into this list.
    assert smiles_to_inchikey14("OC[C@H]1O[C@H](O)[C@H](O)[C@@H](O)[C@@H]1O") not in cand_keys
    assert smiles_to_inchikey14("O=c1cc(-c2ccccc2)oc2cc(O)cc(O)c12") not in cand_keys


def test_novel_isomer_mrr25_beats_library_only_and_chance():
    """True SMILES held out of the spectral library; present in the structure index.

    Spectral-library-only (no isomer DB) cannot emit the held-out SMILES, so
    novel MRR stays 0. Neighbor MS2 + fingerprint must put the index hit in top 25.
    """
    lib, queries, labels, isomer_smiles = _library_and_queries()
    sindex = build_structure_index(isomer_smiles)
    fp_cfg = {
        "formula": {"enabled": True, "ppm": 10, "max_results": 15},
        "spectrum": {"enabled": True, "mz_tolerance_da": 0.05, "ppm": 20, "min_peaks": 1},
        "fingerprint": {
            "enabled": True,
            "ms2_identity_min": 0.85,
            "n_neighbors": 8,
            "min_neighbor_sim": 0.05,
            "method": "average",
            "loose_window_da": 2.0,
            "loose_window_ppm": 50.0,
        },
    }
    lib_only = LibraryRanker(k=25, extra_smiles=[], structure_index=None, config=fp_cfg)
    lib_only.fit(lib)
    pred_off = lib_only.predict(queries)
    lists_off = _parse_pred(pred_off)
    mrr_off = mrr_at_k(lists_off, labels, k=25)
    assert mrr_off == 0.0

    ranker = LibraryRanker(k=25, extra_smiles=[], structure_index=sindex, config=fp_cfg)
    ranker.fit(lib)
    lib_keys = {smiles_to_inchikey14(str(s)) for s in ranker.index.smiles.tolist()}
    for true in labels:
        assert smiles_to_inchikey14(true) not in lib_keys
        form = formula_from_smiles(true)
        assert smiles_to_inchikey14(true) in {
            smiles_to_inchikey14(s) for s in sindex.lookup(form)
        }

    pred = ranker.predict(queries)
    lists_fp = _parse_pred(pred)
    for ranked in lists_fp:
        assert 1 <= len(ranked) <= 25
    mrr_fp = mrr_at_k(lists_fp, labels, k=25)

    n_cands = [len(_all_isomers(g)) for g in GROUPS]
    # Uniform rank among formula-matched isomers (all fit in 25, so chance is H_n / n).
    chance = sum(sum(1.0 / i for i in range(1, n + 1)) / n for n in n_cands) / len(n_cands)

    for ranked, true, group in zip(lists_fp, labels, GROUPS):
        assert reciprocal_rank(ranked, true, k=25) > 0.0
        decoy = str(group["decoys"][-1])
        true_key = smiles_to_inchikey14(true)
        decoy_key = smiles_to_inchikey14(decoy)
        true_pos = next(
            i for i, s in enumerate(ranked) if smiles_to_inchikey14(s) == true_key
        )
        decoy_pos = next(
            (i for i, s in enumerate(ranked) if smiles_to_inchikey14(s) == decoy_key),
            99,
        )
        assert true_pos < decoy_pos

    assert mrr_fp > mrr_off
    assert mrr_fp > chance
    assert mrr_fp >= 0.3
    # Printed for EXP_SUMMARY; this is the number the gold hunt needs.
    print(f"novel_isomer_mrr25={mrr_fp:.6f} chance={chance:.6f} library_only={mrr_off:.6f}")
    assert ranker.last_fingerprint_fill is True


def test_max_structure_fill_caps_new_isomer_extras():
    """New structure-index fills are capped by Tanimoto when configured."""
    lib, queries, labels, isomer_smiles = _library_and_queries()
    true = labels[0]
    true_key = smiles_to_inchikey14(true)
    assert true_key
    sindex = build_structure_index(unique_smiles([true] + isomer_smiles))
    # Count how many structure extras exist for the predicted formulas without a cap.
    uncapped_cfg = {
        "formula": {"enabled": True, "ppm": 10, "max_results": 15},
        "spectrum": {"enabled": True, "mz_tolerance_da": 0.05, "ppm": 20, "min_peaks": 1},
        "fingerprint": {
            "enabled": True,
            "ms2_identity_min": 0.85,
            "n_neighbors": 8,
            "min_neighbor_sim": 0.05,
            "method": "average",
            "loose_window_da": 2.0,
            "loose_window_ppm": 50.0,
            "max_structure_fill": 0,
        },
    }
    capped_cfg = {
        **uncapped_cfg,
        "fingerprint": {**uncapped_cfg["fingerprint"], "max_structure_fill": 2},
    }
    row = queries.iloc[0]
    peaks = queries.iloc[0]["peaks"] if "peaks" in queries.columns else None
    qmz = [float(row["precursor_mz"])]
    qadd = [str(row["adduct"])]
    qpeaks = [peaks]

    open_ranker = LibraryRanker(
        k=25, extra_smiles=[], structure_index=sindex, config=uncapped_cfg
    )
    open_ranker.fit(lib)
    open_ranker.collect_candidate_scores(
        qmz, qadd, qpeaks, exclude_inchikey14=true_key
    )
    n_open = int(open_ranker.last_n_fp_candidates)

    capped = LibraryRanker(
        k=25, extra_smiles=[], structure_index=sindex, config=capped_cfg
    )
    capped.fit(lib)
    scores = capped.collect_candidate_scores(
        qmz, qadd, qpeaks, exclude_inchikey14=true_key
    )
    n_capped = int(capped.last_n_fp_candidates)
    assert n_open > n_capped
    assert n_capped <= n_open
    # Library shortlist is retained; only new fills are capped at 2.
    assert n_capped <= capped.max_candidates + 2
    assert any(smiles_to_inchikey14(c.smiles) == true_key for c in scores)
