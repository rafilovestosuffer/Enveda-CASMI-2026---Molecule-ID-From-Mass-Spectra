"""EXP001 child-005: child-004 stack on the frozen real-train novel holdout.

Not a leaderboard score. Does not submit. Does not print SMILES or peaks.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legacy.baseline import LibraryRanker
from src.io_utils import (
    discover_columns,
    drop_label_columns,
    find_train,
    is_readable_table,
    load_config,
    write_json,
)
from legacy.library_sample import load_deduped_library
from src.metric import mrr_at_k, parse_ranked_smiles
from legacy.structure_index import load_structure_index_for_notebook

HERE = Path(__file__).resolve().parent
SEED = 17
TARGET_N = 400
K = 25
ETA_KILL_SEC = 30 * 60


def _require_frozen(root: Path) -> dict[str, Any]:
    marker = root / "splits" / "FROZEN"
    cv_path = root / "splits" / "cv_v1.json"
    if not marker.exists():
        raise SystemExit("missing splits/FROZEN. Propose + confirm freeze on real train first.")
    payload = json.loads(cv_path.read_text(encoding="utf-8"))
    source = str(payload.get("source") or "")
    if not source.startswith("real_train:"):
        raise SystemExit(f"freeze source is not real_train: {source}")
    return payload


def _polarity(adduct: str) -> str:
    return "neg" if "-" in str(adduct or "") else "pos"


def stratified_subset(df: pd.DataFrame, n: int, seed: int, mz_col: str, adduct_col: str) -> pd.DataFrame:
    if len(df) <= n:
        return df.copy()
    work = df.copy()
    work["_mz"] = pd.to_numeric(work[mz_col], errors="coerce")
    work = work[work["_mz"].notna()]
    work["_pol"] = work[adduct_col].astype(str).map(_polarity) if adduct_col in work.columns else "pos"
    work["_q"] = pd.qcut(work["_mz"], 4, labels=False, duplicates="drop")
    work["_stratum"] = work["_pol"] + "_" + work["_q"].astype(str)
    rng = np.random.default_rng(seed)
    picked: list[int] = []
    leftover: list[int] = []
    groups = work.groupby("_stratum", sort=False)
    total = len(work)
    for _, grp in groups:
        want = int(round(n * len(grp) / total))
        want = min(max(want, 0), len(grp))
        idxs = grp.index.to_numpy()
        if want:
            chosen = rng.choice(idxs, size=want, replace=False)
            picked.extend(int(i) for i in chosen.tolist())
            leftover.extend(int(i) for i in idxs if i not in set(chosen.tolist()))
        else:
            leftover.extend(int(i) for i in idxs)
    if len(picked) < n and leftover:
        extra = rng.choice(np.asarray(leftover), size=min(n - len(picked), len(leftover)), replace=False)
        picked.extend(int(i) for i in extra.tolist())
    if len(picked) > n:
        picked = [int(i) for i in rng.choice(np.asarray(picked), size=n, replace=False).tolist()]
    return work.loc[sorted(picked)].drop(columns=["_mz", "_pol", "_q", "_stratum"]).reset_index(drop=True)


def main() -> Path:
    t0 = time.monotonic()
    cfg = load_config(ROOT)
    payload = _require_frozen(ROOT)
    train = find_train(ROOT)
    if train is None or "fixtures" in train.parts or not is_readable_table(train):
        raise SystemExit("real train.parquet is not ready")
    holdout = [str(k) for k in (payload.get("novel_holdout_inchikey14") or [])]
    if not holdout:
        raise SystemExit("freeze has no novel_holdout_inchikey14")

    print(f"train={train} n_freeze_rows={payload.get('n_rows')} n_mols={payload.get('n_molecules')}", flush=True)
    print(f"holdout_keys={len(holdout)}", flush=True)
    rng = np.random.default_rng(SEED)
    query_keys = list(holdout)
    if len(query_keys) > TARGET_N * 2:
        query_keys = [str(k) for k in rng.choice(np.asarray(query_keys), size=TARGET_N * 2, replace=False)]

    queries = load_deduped_library(
        train, cfg, include_keys=query_keys, max_spectra=len(query_keys)
    )
    qcols = discover_columns(queries, cfg)
    id_col = qcols["id"]
    smi_col = qcols["smiles"]
    mz_col = qcols["precursor_mz"]
    adduct_col = qcols["adduct"] or "adduct"
    if id_col is None or smi_col is None or mz_col is None:
        raise SystemExit(f"query columns missing: {qcols}")
    if len(queries) > TARGET_N:
        queries = stratified_subset(queries, TARGET_N, SEED, mz_col, adduct_col)
    labels = queries[smi_col].astype(str).tolist()
    qids = queries[id_col].astype(str).tolist()
    print(f"n_oof_queries={len(queries)}", flush=True)

    library = load_deduped_library(
        train,
        cfg,
        exclude_keys=holdout,
        max_spectra=int((cfg.get("library_sample") or {}).get("max_spectra") or 15_000),
    )
    print(f"library_spectra={len(library)}", flush=True)

    sindex = load_structure_index_for_notebook(ROOT)
    print(
        f"structure_index={'present' if sindex else 'missing'} "
        f"fitting n={len(library)}",
        flush=True,
    )
    ranker = LibraryRanker(k=K, config=cfg, structure_index=sindex)
    ranker.fit(library)
    print(f"fit_sec={time.monotonic() - t0:.1f} index_n={len(ranker.index or [])}", flush=True)

    q_pred = drop_label_columns(queries, id_col=id_col)
    t_pred = time.monotonic()
    probe = q_pred.iloc[: min(8, len(q_pred))]
    _ = ranker.predict(probe)
    probe_sec = time.monotonic() - t_pred
    eta = probe_sec / max(len(probe), 1) * len(q_pred)
    print(f"predict_eta_sec={eta:.1f} after_{len(probe)}={probe_sec:.1f}", flush=True)
    if eta > ETA_KILL_SEC:
        raise SystemExit(f"kill switch: predict ETA {eta:.0f}s > {ETA_KILL_SEC}s")

    ranked = ranker.predict(q_pred)
    rid = id_col if id_col in ranked.columns else str(ranked.columns[0])
    pred_map = dict(zip(ranked[rid].astype(str), ranked["smiles"].astype(str)))
    pred_lists = [parse_ranked_smiles(pred_map.get(i, ""), k=K) for i in qids]
    score = float(mrr_at_k(pred_lists, labels, k=K))
    print(f"frozen_oof_mrr25={score:.6f}", flush=True)

    result = {
        "parent": "EXP001",
        "child": "child-005",
        "experiment_name": "expA09_real_train_frozen_oof",
        "directed_by": "agent",
        "solid_or_explosive": "solid",
        "model": "child004_retrieval_stack",
        "k": K,
        "uses_test_labels": False,
        "real_train_downloaded": True,
        "score_kind": "frozen_novel_holdout_mrr25",
        "not_a_leaderboard_score": True,
        "n_oof_queries": len(qids),
        "n_library_spectra": int(len(library)),
        "n_holdout_keys": len(holdout),
        "local_mrr25": score,
        "own_public_score": None,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "notes": (
            "Child-004 stack on the confirmed InChIKey14 freeze. Holdout keys "
            "removed from the searchable library. One spectrum per key. "
            "No SMILES logged."
        ),
    }
    out = HERE / "result_child_005.json"
    write_json(out, result)
    print(f"wrote {out}", flush=True)
    return out


if __name__ == "__main__":
    main()
