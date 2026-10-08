"""Classify public GNPS leave-InChIKey14-out misses. Counts only; no SMILES dumps.

Recomputes the same stratified 400-query protocol as child-002. Not a LB score.
"""

from __future__ import annotations

import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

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
from legacy.formula import (  # noqa: E402
    DEFAULT_BOUNDS,
    formula_from_smiles,
    formula_mass,
    formulas_from_precursor,
    normalize_adduct,
    parse_formula,
    precursor_to_neutral,
)
from src.io_utils import load_config, write_json  # noqa: E402
from src.metric import mrr_at_k, smiles_to_inchikey14  # noqa: E402
from legacy.ranking_fusion import rank_fused  # noqa: E402
from legacy.spectrum_sim import peaks_usable  # noqa: E402
from legacy.structure_index import load_structure_index_for_notebook  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT_JSON = HERE / "oof_error_buckets.json"
K_RANK = 25


def _pct(n: int, den: int) -> float:
    if den <= 0:
        return 0.0
    return round(100.0 * n / den, 1)


def _true_in_formulas(true_form: str | None, formulas: set[str]) -> bool:
    return bool(true_form) and true_form in formulas


def _key_in_smiles(true_key: str, smiles_list: list[str]) -> bool:
    if not true_key:
        return False
    for smi in smiles_list:
        if smiles_to_inchikey14(smi) == true_key:
            return True
    return False


def _bounds_overflow(true_form: str | None) -> bool:
    counts = parse_formula(true_form) if true_form else None
    if not counts:
        return False
    for el, (lo, hi) in DEFAULT_BOUNDS.items():
        n = int(counts.get(el) or 0)
        if n < lo or n > hi:
            return True
    return False


def _ppm_of_true(true_form: str | None, mz: float, adduct: str) -> float | None:
    counts = parse_formula(true_form) if true_form else None
    if not counts:
        return None
    neutral = precursor_to_neutral(mz, adduct)
    if neutral is None or neutral <= 0:
        return None
    exact = formula_mass(counts)
    return abs(exact - neutral) / neutral * 1e6


def classify_query(
    *,
    rank: int | None,
    adduct_raw: str,
    adduct_canon: str | None,
    true_form: str | None,
    query_formulas: set[str],
    in_index: bool,
    in_candidates: bool,
    n_scanned: int,
    n_neighbors: int,
    q_has_peaks: bool,
    bounds_overflow: bool,
    ppm_true: float | None,
    true_in_long_enum: bool,
) -> str:
    """Exclusive miss bucket. Hits are 'hit'."""
    if rank is not None and rank <= K_RANK:
        return "hit"
    if adduct_canon is None:
        return "unrecognized_adduct"
    if not query_formulas:
        if bounds_overflow:
            return "formula_bounds_overflow"
        if ppm_true is not None and ppm_true > 10.0:
            return "formula_ppm_miss"
        return "formula_enum_empty"
    if not _true_in_formulas(true_form, query_formulas):
        if bounds_overflow:
            return "formula_bounds_overflow"
        if ppm_true is not None and ppm_true > 10.0:
            return "formula_ppm_miss"
        if true_in_long_enum:
            return "formula_truncated_max_results"
        return "wrong_formula"
    if not in_index:
        return "formula_ok_not_in_isomer_index"
    if not in_candidates:
        return "formula_ok_in_index_not_gathered"
    if not q_has_peaks:
        return "ms2_peaks_empty"
    if n_scanned <= 0 and n_neighbors <= 0:
        return "ms2_window_empty"
    return "formula_ok_in_index_poor_rank"


def main() -> Path:
    t0 = time.monotonic()
    if not PUBLIC.is_file():
        raise SystemExit(f"missing {PUBLIC}")
    root_cfg = load_config(ROOT)
    df = load_public_library()
    compounds = compound_table(df)
    queries = stratified_subset(compounds, TARGET_N, SEED)
    sindex = load_structure_index_for_notebook(ROOT)
    cfg = ranker_config(root_cfg, mode="fusion")
    ranker = LibraryRanker(k=K, config=cfg, structure_index=sindex)
    ranker.fit(df)
    print(
        f"n_oof={len(queries)} lib={len(df)} index_n={len(ranker.index or [])} "
        f"sindex={sindex.n_compounds if sindex else 0}",
        flush=True,
    )

    buckets: Counter[str] = Counter()
    flags: Counter[str] = Counter()
    adduct_unknown: Counter[str] = Counter()
    ranks: list[int | None] = []
    labels: list[str] = []
    preds: list[list[str]] = []
    weights = ranker.fusion_weights

    t_loop = time.monotonic()
    for n_done, (_, row) in enumerate(queries.iterrows()):
        src = df.iloc[int(row["row_idx"])]
        smi = str(src.get("normalized_smiles") or src.get("smiles") or "")
        key = str(row["inchikey14"])
        mz = float(row["precursor_mz"])
        adduct = str(row["adduct"] or "")
        peaks = src.get("peaks")
        true_form = formula_from_smiles(smi)
        adduct_canon = normalize_adduct(adduct)
        query_formulas = ranker._query_formula_set([mz], [adduct])
        index_hits = sindex.lookup(true_form) if (sindex and true_form) else []
        in_index = _key_in_smiles(key, index_hits)
        q_has_peaks = peaks_usable(peaks, ranker.spec_min_peaks)
        bounds_overflow = _bounds_overflow(true_form)
        ppm_true = _ppm_of_true(true_form, mz, adduct)
        long_hits = (
            formulas_from_precursor(mz, adduct, ppm=50.0, max_results=80)
            if adduct_canon
            else []
        )
        true_in_long = bool(true_form) and any(h.formula == true_form for h in long_hits)

        scores = ranker.collect_candidate_scores(
            [mz], [adduct], [peaks], exclude_inchikey14=key
        )
        ranked = rank_fused(
            scores,
            k=K_RANK,
            weights=weights,
            window_da=ranker.window_da,
            identity_first=True,
            mode="fusion",
        )
        rank: int | None = None
        for i, pred in enumerate(ranked, start=1):
            if smiles_to_inchikey14(pred) == key:
                rank = i
                break
        in_candidates = any(smiles_to_inchikey14(c.smiles) == key for c in scores)
        n_neighbors = len(getattr(ranker, "_last_neighbor_pairs", []) or [])
        n_scanned = int(ranker.last_n_candidates)
        bucket = classify_query(
            rank=rank,
            adduct_raw=adduct,
            adduct_canon=adduct_canon,
            true_form=true_form,
            query_formulas=query_formulas,
            in_index=in_index,
            in_candidates=in_candidates,
            n_scanned=n_scanned,
            n_neighbors=n_neighbors,
            q_has_peaks=q_has_peaks,
            bounds_overflow=bounds_overflow,
            ppm_true=ppm_true,
            true_in_long_enum=true_in_long,
        )
        buckets[bucket] += 1
        ranks.append(rank)
        labels.append(smi)
        preds.append(ranked)

        if adduct_canon is None:
            token = adduct.strip() or "<empty>"
            if len(token) > 40:
                token = token[:40]
            adduct_unknown[token] += 1
        if not q_has_peaks:
            flags["flag_empty_ms2"] += 1
        if n_scanned <= 0:
            flags["flag_ms2_window_empty"] += 1
        if n_neighbors <= 0:
            flags["flag_no_ms2_neighbors"] += 1
        if adduct_canon is None:
            flags["flag_unrecognized_adduct"] += 1
        if bounds_overflow:
            flags["flag_bounds_overflow"] += 1
        if ppm_true is not None and ppm_true > 10.0:
            flags["flag_ppm_gt_10"] += 1
        if true_form and true_form in query_formulas:
            flags["flag_formula_ok"] += 1
        if in_index:
            flags["flag_in_isomer_index"] += 1
        if in_candidates:
            flags["flag_in_candidates"] += 1
        if rank is not None and rank <= K_RANK:
            flags["flag_hit"] += 1

        if (n_done + 1) % 50 == 0:
            print(
                f"classified={n_done+1}/{len(queries)} sec={time.monotonic()-t_loop:.1f}",
                flush=True,
            )

    n = len(queries)
    n_miss = n - int(buckets.get("hit", 0))
    mrr = float(mrr_at_k(preds, labels, k=K_RANK))
    bucket_rows = []
    for name, count in buckets.most_common():
        bucket_rows.append(
            {
                "bucket": name,
                "n": int(count),
                "pct_of_400": _pct(int(count), n),
                "pct_of_misses": _pct(int(count), n_miss) if name != "hit" else None,
            }
        )
    result: dict[str, Any] = {
        "n_queries": n,
        "n_hit": int(buckets.get("hit", 0)),
        "n_miss": n_miss,
        "hit_rate_pct": _pct(int(buckets.get("hit", 0)), n),
        "local_mrr25": mrr,
        "not_a_leaderboard_score": True,
        "buckets": bucket_rows,
        "overlapping_flags_pct_of_400": {
            k: {"n": int(v), "pct": _pct(int(v), n)} for k, v in flags.most_common()
        },
        "unrecognized_adduct_tokens": [
            {"token": tok, "n": int(c), "pct_of_400": _pct(int(c), n)}
            for tok, c in adduct_unknown.most_common(15)
        ],
        "elapsed_sec": round(time.monotonic() - t0, 1),
    }
    write_json(OUT_JSON, result)
    print(f"mrr25={mrr:.6f} hit={buckets.get('hit', 0)}/{n} miss={n_miss}", flush=True)
    for row in bucket_rows:
        print(
            f"bucket {row['bucket']}: n={row['n']} pct400={row['pct_of_400']} "
            f"pct_miss={row['pct_of_misses']}",
            flush=True,
        )
    print(f"wrote {OUT_JSON}", flush=True)
    return OUT_JSON


if __name__ == "__main__":
    main()
