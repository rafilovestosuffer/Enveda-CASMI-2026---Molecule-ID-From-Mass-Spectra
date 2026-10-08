"""EXP001 child-013: uncapped ChEBI + tighter H01 formula list (max_results=3).

Hypothesis: child-010/012 kept ~0.206 because wrong-formula isomers from the
15-formula H01 set dilute Tanimoto ranking. Restrict formula enum to top-3
while keeping the uncapped structure index for coverage.

Public-GNPS leave-InChIKey14-out, 400 queries, seed 17. Does not submit.
Does not touch the live formula_isomers.parquet (child-004 keep).
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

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
from run_child_004 import coverage_row, summarize_coverage  # noqa: E402
from legacy.baseline import LibraryRanker  # noqa: E402
from src.io_utils import load_config, write_json  # noqa: E402
from src.metric import mrr_at_k, smiles_to_inchikey14  # noqa: E402
from legacy.structure_index import load_structure_index  # noqa: E402

HERE = Path(__file__).resolve().parent
CHILD004_MRR = 0.263
CHILD010_MRR = 0.206
FORMULA_MAX = 3
UNCAPPED = ROOT / "data" / "external" / "chebi_uncapped" / "formula_isomers.parquet"


def main() -> Path:
    t0 = time.monotonic()
    if not PUBLIC.is_file():
        raise SystemExit(f"missing {PUBLIC}")
    if not UNCAPPED.is_file():
        raise SystemExit(f"missing {UNCAPPED}")
    root_cfg = load_config(ROOT)
    df = load_public_library()
    compounds = compound_table(df)
    queries = stratified_subset(compounds, TARGET_N, SEED)
    n = len(queries)
    sindex = load_structure_index(UNCAPPED)
    if sindex is None or sindex.n_compounds < 100_000:
        raise SystemExit(
            f"expected the uncapped index (>=100000 compounds), got "
            f"{0 if sindex is None else sindex.n_compounds}"
        )
    print(
        f"n_oof={n} lib={len(df)} sindex={sindex.n_compounds} "
        f"formulas={sindex.n_formulas} formula_max_results={FORMULA_MAX}",
        flush=True,
    )
    cfg = ranker_config(root_cfg, mode="fusion")
    fcfg = dict(cfg.get("formula") or {})
    fcfg["max_results"] = FORMULA_MAX
    cfg["formula"] = fcfg
    # Explicit uncapped fill (default 0); isolate the formula-list change.
    fpcfg = dict(cfg.get("fingerprint") or {})
    fpcfg["max_structure_fill"] = 0
    cfg["fingerprint"] = fpcfg
    ranker = LibraryRanker(k=K, config=cfg, structure_index=sindex)
    ranker.fit(df)
    preds: list[list[str]] = []
    labels: list[str] = []
    flags: list[dict[str, bool]] = []
    n_hit = 0
    n_ok_not_miss = 0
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
        qforms = set(getattr(ranker, "last_query_formulas", ()) or ())
        cov = coverage_row(smi=smi, key=key, qforms=qforms, sindex=sindex)
        flags.append(cov)
        preds.append(ranked)
        labels.append(smi)
        hit = any(smiles_to_inchikey14(p) == key for p in ranked[:K])
        if hit:
            n_hit += 1
        elif cov["formula_ok_not_in_index"]:
            n_ok_not_miss += 1
        if (n_done + 1) % 50 == 0:
            print(
                f"ranked={n_done + 1}/{n} sec={time.monotonic() - t_loop:.1f}",
                flush=True,
            )
    mrr = float(mrr_at_k(preds, labels, k=K))
    cov = summarize_coverage(flags, n)
    print(
        f"gnps_oof_mrr25_child004={CHILD004_MRR:.6f} child010={CHILD010_MRR:.6f} "
        f"child013={mrr:.6f} hit={n_hit} "
        f"formula_ok_not_in_index={cov['n_formula_ok_not_in_index']}/{n} "
        f"({cov['pct_of_400']}%)",
        flush=True,
    )
    result = {
        "parent": "EXP001",
        "child": "child-013",
        "experiment_name": "expA13_formula_top3_uncapped_index",
        "directed_by": "agent",
        "score_kind": "public_gnps_leave_inchikey14_out_mrr25",
        "not_a_leaderboard_score": True,
        "n_oof_queries": n,
        "n_library_spectra": int(len(df)),
        "structure_index_compounds": int(sindex.n_compounds),
        "structure_index_formulas": int(sindex.n_formulas),
        "formula_max_results": FORMULA_MAX,
        "local_mrr25_child004": CHILD004_MRR,
        "local_mrr25_child010": CHILD010_MRR,
        "local_mrr25": mrr,
        "n_hit": n_hit,
        "formula_ok_not_in_index": cov,
        "exclusive_formula_ok_not_in_index_misses": n_ok_not_miss,
        "own_public_score": 0.057,
        "own_public_ref": "56518476",
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "notes": (
            "Uncapped ChEBI side-index + formula.max_results=3. "
            "Live formula_isomers.parquet stays child-004 (39958). Not submitted."
        ),
    }
    out = HERE / "result_child_013.json"
    write_json(out, result)
    print(f"wrote {out}", flush=True)
    return out


if __name__ == "__main__":
    main()
