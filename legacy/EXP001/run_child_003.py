"""EXP001 child-003: CHNOPS+F/Cl/Br formula enum on the same GNPS OOF.

Public-library OOF, not a competition / LB score. Does not submit.
Does not dump SMILES or peak lists. Same 400-query protocol as child-002.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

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
from src.io_utils import load_config, write_json  # noqa: E402
from src.metric import mrr_at_k  # noqa: E402
from legacy.structure_index import load_structure_index_for_notebook  # noqa: E402

HERE = Path(__file__).resolve().parent
BEFORE_MRR = 0.17177245849265987


def main() -> Path:
    t0 = time.monotonic()
    if not PUBLIC.is_file():
        raise SystemExit(f"missing {PUBLIC}")
    root_cfg = load_config(ROOT)
    df = load_public_library()
    compounds = compound_table(df)
    n_compounds = int(len(compounds))
    queries = stratified_subset(compounds, TARGET_N, SEED)
    sindex = load_structure_index_for_notebook(ROOT)
    print(
        f"n_oof={len(queries)} lib={len(df)} sindex={sindex.n_compounds if sindex else 0} "
        f"formulas={sindex.n_formulas if sindex else 0}",
        flush=True,
    )
    cfg = ranker_config(root_cfg, mode="fusion")
    ranker = LibraryRanker(k=K, config=cfg, structure_index=sindex)
    ranker.fit(df)

    preds: list[list[str]] = []
    labels: list[str] = []
    t_loop = time.monotonic()
    for n_done, (_, row) in enumerate(queries.iterrows()):
        src = df.iloc[int(row["row_idx"])]
        smi = str(src.get("normalized_smiles") or src.get("smiles") or "")
        key = str(row["inchikey14"])
        ranked = ranker.rank_one(
            precursor_mz=float(row["precursor_mz"]),
            adduct=str(row["adduct"]),
            peaks=src.get("peaks"),
            exclude_inchikey14=key,
        )
        preds.append(ranked)
        labels.append(smi)
        if (n_done + 1) % 50 == 0:
            print(
                f"ranked={n_done+1}/{len(queries)} sec={time.monotonic()-t_loop:.1f}",
                flush=True,
            )
    mrr = float(mrr_at_k(preds, labels, k=K))
    keep = mrr > BEFORE_MRR + 1e-6
    print(
        f"gnps_oof_mrr25_before={BEFORE_MRR:.6f} after={mrr:.6f} keep={keep}",
        flush=True,
    )
    result = {
        "parent": "EXP001",
        "child": "child-003",
        "experiment_name": "expA07_halogen_formula_enum",
        "directed_by": "agent",
        "solid_or_explosive": "solid",
        "model": "library_fusion_chnops_fclbr",
        "k": K,
        "uses_test_labels": False,
        "real_train_downloaded": False,
        "user_has_entered": False,
        "score_kind": "public_gnps_leave_inchikey14_out_mrr25",
        "not_a_leaderboard_score": True,
        "n_library_spectra": int(len(df)),
        "n_unique_inchikey14": n_compounds,
        "n_oof_queries": len(queries),
        "subset_rule": (
            "leave-InChIKey14-out; one query spectrum per compound "
            f"(most peaks, cap 256); stratified polarity x mz-quartile, seed={SEED}; "
            f"subset {len(queries)}/{n_compounds} compounds"
        ),
        "local_mrr25_before": BEFORE_MRR,
        "local_mrr25_after": mrr,
        "keep": keep,
        "structure_index_compounds": sindex.n_compounds if sindex else 0,
        "structure_index_formulas": sindex.n_formulas if sindex else 0,
        "own_public_score": None,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "notes": (
            "Same 400-query GNPS OOF as child-002. Fix: enumerate F/Cl/Br in H01 "
            "and rebuild the local ChEBI isomer parquet (no re-fetch). "
            "Not a Kaggle LB number."
        ),
    }
    out = HERE / "result_child_003.json"
    write_json(out, result)
    child = {
        "parent": "EXP001",
        "child": "child-003",
        "experiment_name": "expA07_halogen_formula_enum",
        "directed_by": "agent",
        "description": (
            "CHNOPS+F/Cl/Br formula enum + rebuilt local ChEBI isomer index; "
            "same 400-query GNPS leave-InChIKey14-out as child-002."
        ),
        "model": "library_fusion_chnops_fclbr",
        "k": 25,
        "uses_test_labels": False,
        "h02_denovo": "fingerprint_fill",
        "local_mrr25_before": BEFORE_MRR,
        "local_mrr25_after": mrr,
        "keep": keep,
        "notes": (
            "Public-library OOF, not a public LB score. Identity MS2 hits stay first."
        ),
    }
    child_path = HERE / "config" / "child-003.yaml"
    child_path.write_text(
        yaml.safe_dump(child, sort_keys=False, default_flow_style=False),
        encoding="utf-8",
    )
    print(f"wrote {out} and {child_path}", flush=True)
    return out


if __name__ == "__main__":
    main()
