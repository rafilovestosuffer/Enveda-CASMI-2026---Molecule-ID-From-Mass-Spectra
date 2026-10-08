"""EXP001 child-004: expand ChEBI isomer index beyond 3-star (all-star lite).

Public-library OOF, not a competition / LB score. Does not submit.
Does not dump SMILES or peak lists. Same 400-query protocol as child-003.
If MRR@25 is not better than child-003, restore the child-003 parquet.
"""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_child_002 import (  # noqa: E402
    K,
    PUBLIC,
    SEED,
    TARGET_N,
    compound_table,
    load_public_library,
    ranker_config,
    stratified_subset,
)
from legacy.baseline import LibraryRanker  # noqa: E402
from legacy.formula import formula_from_smiles  # noqa: E402
from src.io_utils import load_config, write_json  # noqa: E402
from src.metric import mrr_at_k, smiles_to_inchikey14  # noqa: E402
from legacy.structure_index import (  # noqa: E402
    load_structure_index,
    load_structure_index_for_notebook,
)

HERE = Path(__file__).resolve().parent
BEFORE_MRR = 0.24116242167490243
EXTERNAL = ROOT / "data" / "external"
PARQUET = EXTERNAL / "formula_isomers.parquet"
META = EXTERNAL / "STRUCTURE_SOURCE.json"
BAK_PARQUET = EXTERNAL / "formula_isomers.parquet.child003_bak"
BAK_META = EXTERNAL / "STRUCTURE_SOURCE.json.child003_bak"


def _key_in_smiles(true_key: str, smiles_list: list[str]) -> bool:
    if not true_key:
        return False
    for smi in smiles_list:
        if smiles_to_inchikey14(smi) == true_key:
            return True
    return False


def coverage_row(
    *,
    smi: str,
    key: str,
    qforms: set[str],
    sindex,
) -> dict[str, bool]:
    true_form = formula_from_smiles(smi)
    index_hits = sindex.lookup(true_form) if (sindex and true_form) else []
    in_index = _key_in_smiles(key, index_hits)
    formula_ok = bool(true_form) and true_form in qforms
    return {
        "formula_ok": formula_ok,
        "in_index": in_index,
        "formula_ok_not_in_index": bool(formula_ok and not in_index),
    }


def summarize_coverage(flags: list[dict[str, bool]], n: int) -> dict[str, Any]:
    n_ok = sum(1 for f in flags if f["formula_ok"])
    n_in = sum(1 for f in flags if f["in_index"])
    n_ok_not = sum(1 for f in flags if f["formula_ok_not_in_index"])
    return {
        "n_formula_ok": n_ok,
        "n_in_index": n_in,
        "n_formula_ok_not_in_index": n_ok_not,
        "pct_of_400": round(100.0 * n_ok_not / n, 1) if n else 0.0,
    }


def restore_child_003() -> None:
    if BAK_PARQUET.is_file():
        shutil.copy2(BAK_PARQUET, PARQUET)
    if BAK_META.is_file():
        shutil.copy2(BAK_META, META)
    print("reverted formula_isomers.parquet to child-003 bak", flush=True)


def main() -> Path:
    t0 = time.monotonic()
    if not PUBLIC.is_file():
        raise SystemExit(f"missing {PUBLIC}")
    if not BAK_PARQUET.is_file():
        raise SystemExit(f"missing {BAK_PARQUET} (child-003 backup)")
    root_cfg = load_config(ROOT)
    df = load_public_library()
    compounds = compound_table(df)
    n_compounds = int(len(compounds))
    queries = stratified_subset(compounds, TARGET_N, SEED)
    n = len(queries)
    before_idx = load_structure_index(BAK_PARQUET)
    after_idx = load_structure_index_for_notebook(ROOT)
    print(
        f"n_oof={n} lib={len(df)} before_sindex={before_idx.n_compounds if before_idx else 0} "
        f"after_sindex={after_idx.n_compounds if after_idx else 0} "
        f"after_formulas={after_idx.n_formulas if after_idx else 0}",
        flush=True,
    )
    cfg = ranker_config(root_cfg, mode="fusion")
    ranker = LibraryRanker(k=K, config=cfg, structure_index=after_idx)
    ranker.fit(df)

    preds: list[list[str]] = []
    labels: list[str] = []
    before_flags: list[dict[str, bool]] = []
    after_flags: list[dict[str, bool]] = []
    n_hit = 0
    n_ok_not_miss = 0
    t_loop = time.monotonic()
    for n_done, (_, row) in enumerate(queries.iterrows()):
        src = df.iloc[int(row["row_idx"])]
        smi = str(src.get("normalized_smiles") or src.get("smiles") or "")
        key = str(row["inchikey14"])
        mz = float(row["precursor_mz"])
        adduct = str(row["adduct"])
        ranked = ranker.rank_one(
            precursor_mz=mz,
            adduct=adduct,
            peaks=src.get("peaks"),
            exclude_inchikey14=key,
        )
        qforms = set(getattr(ranker, "last_query_formulas", ()) or ())
        before_flags.append(
            coverage_row(smi=smi, key=key, qforms=qforms, sindex=before_idx)
        )
        after_cov = coverage_row(
            smi=smi, key=key, qforms=qforms, sindex=after_idx
        )
        after_flags.append(after_cov)
        preds.append(ranked)
        labels.append(smi)
        hit = any(smiles_to_inchikey14(p) == key for p in ranked[:K])
        if hit:
            n_hit += 1
        elif after_cov["formula_ok_not_in_index"]:
            n_ok_not_miss += 1
        if (n_done + 1) % 50 == 0:
            print(
                f"ranked={n_done+1}/{n} sec={time.monotonic()-t_loop:.1f}",
                flush=True,
            )
    mrr = float(mrr_at_k(preds, labels, k=K))
    keep = mrr > BEFORE_MRR + 1e-6
    n_miss = n - n_hit
    before_cov = summarize_coverage(before_flags, n)
    after_cov = summarize_coverage(after_flags, n)
    exclusive_pct_400 = round(100.0 * n_ok_not_miss / n, 1) if n else 0.0
    exclusive_pct_miss = round(100.0 * n_ok_not_miss / n_miss, 1) if n_miss else 0.0
    print(
        f"gnps_oof_mrr25_before={BEFORE_MRR:.6f} after={mrr:.6f} keep={keep}",
        flush=True,
    )
    print(
        f"formula_ok_not_in_index overlapping before={before_cov['n_formula_ok_not_in_index']}/{n} "
        f"({before_cov['pct_of_400']}%) after={after_cov['n_formula_ok_not_in_index']}/{n} "
        f"({after_cov['pct_of_400']}%)",
        flush=True,
    )
    print(
        f"exclusive_miss_formula_ok_not_in_index after n={n_ok_not_miss} "
        f"pct400={exclusive_pct_400} pct_miss={exclusive_pct_miss} hit={n_hit} miss={n_miss}",
        flush=True,
    )
    if not keep:
        restore_child_003()
    result = {
        "parent": "EXP001",
        "child": "child-004",
        "experiment_name": "expA08_chebi_lite_allstar_index",
        "directed_by": "agent",
        "solid_or_explosive": "explosive",
        "model": "library_fusion_chnops_fclbr_chebi_lite_allstar",
        "k": K,
        "uses_test_labels": False,
        "real_train_downloaded": False,
        "user_has_entered": False,
        "score_kind": "public_gnps_leave_inchikey14_out_mrr25",
        "not_a_leaderboard_score": True,
        "n_library_spectra": int(len(df)),
        "n_unique_inchikey14": n_compounds,
        "n_oof_queries": n,
        "subset_rule": (
            "leave-InChIKey14-out; one query spectrum per compound "
            f"(most peaks, cap 256); stratified polarity x mz-quartile, seed={SEED}; "
            f"subset {n}/{n_compounds} compounds"
        ),
        "local_mrr25_before": BEFORE_MRR,
        "local_mrr25_after": mrr,
        "keep": keep,
        "reverted": (not keep),
        "n_hit": n_hit,
        "n_miss": n_miss,
        "structure_index_compounds_before": before_idx.n_compounds if before_idx else 0,
        "structure_index_formulas_before": before_idx.n_formulas if before_idx else 0,
        "structure_index_compounds_after": after_idx.n_compounds if after_idx else 0,
        "structure_index_formulas_after": after_idx.n_formulas if after_idx else 0,
        "formula_ok_not_in_index_overlapping_before": before_cov,
        "formula_ok_not_in_index_overlapping_after": after_cov,
        "formula_ok_not_in_index_exclusive_miss_after": {
            "n": n_ok_not_miss,
            "pct_of_400": exclusive_pct_400,
            "pct_of_misses": exclusive_pct_miss,
        },
        "own_public_score": None,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "notes": (
            "Same 400-query GNPS OOF as child-003. One fix: expand the structure "
            "index from ChEBI 3-star lite to ChEBI all-star lite (CC BY 4.0). "
            "No other knobs. Not a Kaggle LB number."
        ),
    }
    out = HERE / "result_child_004.json"
    write_json(out, result)
    child = {
        "parent": "EXP001",
        "child": "child-004",
        "experiment_name": "expA08_chebi_lite_allstar_index",
        "directed_by": "agent",
        "description": (
            "ChEBI all-star lite isomer-index expansion; same 400-query GNPS "
            "leave-InChIKey14-out as child-003. Halogen enum unchanged."
        ),
        "model": "library_fusion_chnops_fclbr_chebi_lite_allstar",
        "k": 25,
        "uses_test_labels": False,
        "h02_denovo": "fingerprint_fill",
        "local_mrr25_before": BEFORE_MRR,
        "local_mrr25_after": mrr,
        "keep": keep,
        "reverted": (not keep),
        "notes": (
            "Public-library OOF, not a public LB score. Identity MS2 hits stay first. "
            + ("Kept." if keep else "REJECT: MRR not better than 0.241; restored child-003 index.")
        ),
    }
    child_path = HERE / "config" / "child-004.yaml"
    child_path.write_text(
        yaml.safe_dump(child, sort_keys=False, default_flow_style=False),
        encoding="utf-8",
    )
    print(f"wrote {out} and {child_path}", flush=True)
    return out


if __name__ == "__main__":
    main()
