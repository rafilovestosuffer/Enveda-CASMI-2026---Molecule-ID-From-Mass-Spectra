"""EXP001 child-015: scaled public GNPS spectral library OOF.

Hypothesis: child-004 keep 0.263 used 4004 spectra. A larger licensed GNPS
dump (opt-in GNPS-LIBRARY) should raise leave-InChIKey14-out MRR@25 by covering
more true structures in the spectral library — without growing the isomer index.

Uses ``data/external/gnps_scaled/public_library.parquet`` (side dump). Does not
overwrite the live 4004-row keep. Same stratified 400 protocol / seed 17.
Does not submit.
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
    SEED,
    TARGET_N,
    ranker_config,
    stratified_subset,
)
from run_child_004 import coverage_row, summarize_coverage  # noqa: E402
from legacy.baseline import LibraryRanker  # noqa: E402
from src.io_utils import load_config, write_json  # noqa: E402
from src.metric import mrr_at_k, smiles_to_inchikey14  # noqa: E402
from legacy.structure_index import load_structure_index  # noqa: E402
import pandas as pd  # noqa: E402

HERE = Path(__file__).resolve().parent
CHILD004_MRR = 0.263
SCALED = ROOT / "data" / "external" / "gnps_scaled" / "public_library.parquet"
LIVE_INDEX = ROOT / "data" / "external" / "formula_isomers.parquet"
MIN_SCALED_ROWS = 8_000


def load_scaled_library() -> pd.DataFrame:
    print(f"loading {SCALED}", flush=True)
    df = pd.read_parquet(SCALED)
    if "normalized_smiles" not in df.columns and "smiles" in df.columns:
        df = df.rename(columns={"smiles": "normalized_smiles"})
    print(f"loaded rows={len(df)}", flush=True)
    return df


def compound_table_fast(df: pd.DataFrame) -> pd.DataFrame:
    """Same contract as run_child_002.compound_table; prefers a precomputed key col."""
    import numpy as np

    from run_child_002 import _peak_count, _polarity

    has_key_col = "inchikey14" in df.columns
    key_cache: dict[str, str] = {}
    best: dict[str, dict] = {}
    n = len(df)
    t0 = time.monotonic()
    for i, rec in df.iterrows():
        if (int(i) + 1) % 2000 == 0:
            print(
                f"compound_scan={int(i) + 1}/{n} sec={time.monotonic() - t0:.1f} "
                f"keys={len(best)}",
                flush=True,
            )
        smi = str(rec.get("normalized_smiles") or rec.get("smiles") or "").strip()
        if not smi:
            continue
        if has_key_col:
            key = str(rec.get("inchikey14") or "").strip()
        else:
            key = key_cache.get(smi)
            if key is None:
                key = smiles_to_inchikey14(smi) or ""
                key_cache[smi] = key
        if not key or len(key) != 14:
            continue
        n_peaks = min(_peak_count(rec.get("peaks")), 256)
        if n_peaks < 1:
            continue
        try:
            mz_f = float(rec.get("precursor_mz"))
        except (TypeError, ValueError):
            continue
        if not np.isfinite(mz_f):
            continue
        prev = best.get(key)
        if prev is None or n_peaks > int(prev["n_peaks"]):
            best[key] = {
                "row_idx": int(i),
                "inchikey14": key,
                "n_peaks": int(n_peaks),
                "precursor_mz": mz_f,
                "adduct": str(rec.get("adduct") or ""),
                "polarity": _polarity(str(rec.get("adduct") or "")),
            }
    print(f"compound_table done n={len(best)} sec={time.monotonic() - t0:.1f}", flush=True)
    return pd.DataFrame(list(best.values()))


def main() -> Path:
    t0 = time.monotonic()
    if not SCALED.is_file():
        raise SystemExit(
            f"missing {SCALED}. Fetch first: "
            "python scripts/fetch_public_library.py --out-dir data/external/gnps_scaled "
            "--library GNPS-LIBRARY --max-bytes 200000000 --max-spectra 50000 "
            "--time-budget-sec 900 --force"
        )
    root_cfg = load_config(ROOT)
    df = load_scaled_library()
    if len(df) < MIN_SCALED_ROWS:
        raise SystemExit(
            f"scaled library too small: {len(df)} rows (want >={MIN_SCALED_ROWS})"
        )
    compounds = compound_table_fast(df)
    queries = stratified_subset(compounds, TARGET_N, SEED)
    n = len(queries)
    print(f"loading structure index {LIVE_INDEX}", flush=True)
    sindex = load_structure_index(LIVE_INDEX)
    if sindex is None or sindex.n_compounds < 30_000 or sindex.n_compounds >= 80_000:
        raise SystemExit(
            f"expected child-004 live index (30k–80k), got "
            f"{0 if sindex is None else sindex.n_compounds}"
        )
    print(
        f"n_oof={n} lib={len(df)} compounds={len(compounds)} "
        f"sindex={sindex.n_compounds}",
        flush=True,
    )
    cfg = ranker_config(root_cfg, mode="fusion")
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
        f"gnps_oof_mrr25_child004={CHILD004_MRR:.6f} child015={mrr:.6f} "
        f"hit={n_hit} formula_ok_not_in_index={cov['n_formula_ok_not_in_index']}/{n} "
        f"({cov['pct_of_400']}%)",
        flush=True,
    )
    result = {
        "parent": "EXP001",
        "child": "child-015",
        "experiment_name": "expA15_gnps_library_scale",
        "directed_by": "agent",
        "score_kind": "public_gnps_leave_inchikey14_out_mrr25",
        "not_a_leaderboard_score": True,
        "n_oof_queries": n,
        "n_library_spectra": int(len(df)),
        "n_compounds": int(len(compounds)),
        "structure_index_compounds": int(sindex.n_compounds),
        "structure_index_formulas": int(sindex.n_formulas),
        "scaled_library_path": str(SCALED.relative_to(ROOT)).replace("\\", "/"),
        "local_mrr25_child004": CHILD004_MRR,
        "local_mrr25": mrr,
        "n_hit": n_hit,
        "formula_ok_not_in_index": cov,
        "exclusive_formula_ok_not_in_index_misses": n_ok_not_miss,
        "own_public_score": 0.057,
        "own_public_ref": "56518476",
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "notes": (
            "Opt-in GNPS-LIBRARY side dump (not ALL_GNPS / not NIST). "
            "Live public_library.parquet stays the 4004-row child-004 keep until "
            "this OOF is a keep. Child-004 structure index. Not submitted."
        ),
    }
    out = HERE / "result_child_015.json"
    write_json(out, result)
    print(f"wrote {out}", flush=True)
    return out


if __name__ == "__main__":
    main()
