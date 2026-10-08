"""EXP001 child-002: fusion-weight sweep on public GNPS leave-InChIKey14-out.

Public-library OOF, not a competition / LB score. Does not submit.
Does not dump SMILES or peak lists.
"""

from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legacy.baseline import LibraryRanker
from src.io_utils import load_config, write_json
from src.metric import mrr_at_k, smiles_to_inchikey14
from legacy.ranking_fusion import normalize_weights, rank_fused
from legacy.structure_index import load_structure_index_for_notebook

HERE = Path(__file__).resolve().parent
PUBLIC = ROOT / "data" / "external" / "public_library.parquet"
SEED = 17
TARGET_N = 400
K = 25

# Constrained so formula still dominates precursor delta (synthetic formula-rerank).
GRID: list[dict[str, float]] = [
    {"spectral": 1.0, "formula": 3.0, "fingerprint": 0.0, "precursor_delta": 0.1},
    {"spectral": 1.0, "formula": 3.0, "fingerprint": 0.5, "precursor_delta": 0.1},
    {"spectral": 1.0, "formula": 2.0, "fingerprint": 1.0, "precursor_delta": 0.25},
    {"spectral": 2.0, "formula": 2.0, "fingerprint": 0.5, "precursor_delta": 0.25},
    {"spectral": 1.0, "formula": 1.0, "fingerprint": 2.0, "precursor_delta": 0.25},
    {"spectral": 2.0, "formula": 1.0, "fingerprint": 1.0, "precursor_delta": 0.5},
    {"spectral": 0.5, "formula": 2.0, "fingerprint": 2.0, "precursor_delta": 0.5},
    {"spectral": 1.5, "formula": 1.5, "fingerprint": 1.5, "precursor_delta": 0.2},
]


def _polarity(adduct: str) -> str:
    text = str(adduct or "")
    if "-" in text:
        return "neg"
    return "pos"


def _peak_count(raw: Any) -> int:
    if raw is None:
        return 0
    try:
        return int(len(raw))
    except TypeError:
        return 0


def load_public_library() -> pd.DataFrame:
    df = pd.read_parquet(PUBLIC)
    if "normalized_smiles" not in df.columns and "smiles" in df.columns:
        df = df.rename(columns={"smiles": "normalized_smiles"})
    return df


def compound_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per InChIKey14: query spectrum = most peaks, cap choice at 256."""
    rows: list[dict[str, Any]] = []
    for i, rec in df.iterrows():
        smi = str(rec.get("normalized_smiles") or rec.get("smiles") or "").strip()
        key = smiles_to_inchikey14(smi)
        if not key:
            continue
        n_peaks = min(_peak_count(rec.get("peaks")), 256)
        if n_peaks < 1:
            continue
        mz = rec.get("precursor_mz")
        try:
            mz_f = float(mz)
        except (TypeError, ValueError):
            continue
        if not np.isfinite(mz_f):
            continue
        rows.append(
            {
                "row_idx": int(i),
                "inchikey14": key,
                "n_peaks": int(n_peaks),
                "precursor_mz": mz_f,
                "adduct": str(rec.get("adduct") or ""),
                "polarity": _polarity(str(rec.get("adduct") or "")),
            }
        )
    work = pd.DataFrame(rows)
    if work.empty:
        return work
    work = work.sort_values(["inchikey14", "n_peaks"], ascending=[True, False])
    return work.drop_duplicates("inchikey14", keep="first").reset_index(drop=True)


def stratified_subset(compounds: pd.DataFrame, n: int, seed: int) -> pd.DataFrame:
    """Polarity × precursor-mz quartile, seed 17. At most one spectrum / InChIKey14."""
    if len(compounds) <= n:
        return compounds.copy()
    work = compounds.copy()
    work["mz_q"] = pd.qcut(work["precursor_mz"], 4, labels=False, duplicates="drop")
    work["stratum"] = work["polarity"].astype(str) + "_" + work["mz_q"].astype(str)
    rng = np.random.default_rng(seed)
    groups = defaultdict(list)
    for idx, stratum in enumerate(work["stratum"].tolist()):
        groups[stratum].append(idx)
    picked: list[int] = []
    remaining = []
    target = int(n)
    sizes = {s: len(ix) for s, ix in groups.items()}
    total = sum(sizes.values())
    for stratum, idxs in groups.items():
        want = int(round(target * sizes[stratum] / total))
        want = min(max(want, 0), len(idxs))
        chosen = rng.choice(np.asarray(idxs), size=want, replace=False).tolist() if want else []
        picked.extend(int(i) for i in chosen)
        leftover = [i for i in idxs if i not in set(chosen)]
        remaining.extend(leftover)
    if len(picked) < target and remaining:
        extra = rng.choice(
            np.asarray(remaining), size=min(target - len(picked), len(remaining)), replace=False
        )
        picked.extend(int(i) for i in extra.tolist())
    if len(picked) > target:
        picked = rng.choice(np.asarray(picked), size=target, replace=False).tolist()
        picked = [int(i) for i in picked]
    return work.iloc[sorted(picked)].reset_index(drop=True)


def ranker_config(cfg: dict[str, Any], mode: str) -> dict[str, Any]:
    out = dict(cfg)
    ranking = dict(out.get("ranking") or {})
    ranking["mode"] = mode
    ranking["identity_first"] = True
    out["ranking"] = ranking
    return out


def main() -> Path:
    t0 = time.monotonic()
    if not PUBLIC.is_file():
        raise SystemExit(f"missing {PUBLIC}")
    root_cfg = load_config(ROOT)
    df = load_public_library()
    n_spectra = int(len(df))
    print(f"public_library_rows={n_spectra} bytes={PUBLIC.stat().st_size}", flush=True)
    compounds = compound_table(df)
    n_compounds = int(len(compounds))
    print(f"unique_inchikey14={n_compounds}", flush=True)
    subset_rule = (
        f"leave-InChIKey14-out; one query spectrum per compound "
        f"(most peaks, cap 256); stratified polarity x mz-quartile, seed={SEED}"
    )
    if n_compounds > TARGET_N:
        queries = stratified_subset(compounds, TARGET_N, SEED)
        subset_rule += f"; subset {len(queries)}/{n_compounds} compounds (4004 spectra too many for the loop)"
    else:
        queries = compounds
        subset_rule += f"; all {n_compounds} compounds"
    print(f"n_oof_queries={len(queries)} rule={subset_rule}", flush=True)

    sindex = load_structure_index_for_notebook(ROOT)
    print(
        f"structure_index_compounds={sindex.n_compounds if sindex else 0} "
        f"formulas={sindex.n_formulas if sindex else 0}",
        flush=True,
    )
    cfg = ranker_config(root_cfg, mode="fusion")
    ranker = LibraryRanker(k=K, config=cfg, structure_index=sindex)
    ranker.fit(df)
    print(f"fit_sec={time.monotonic() - t0:.1f} index_n={len(ranker.index or [])}", flush=True)

    def _pack_row(row: pd.Series) -> dict[str, Any]:
        src = df.iloc[int(row["row_idx"])]
        smi = str(src.get("normalized_smiles") or src.get("smiles") or "")
        key = str(row["inchikey14"])
        scores = ranker.collect_candidate_scores(
            [float(row["precursor_mz"])],
            [str(row["adduct"])],
            [src.get("peaks")],
            exclude_inchikey14=key,
        )
        lex = ranker._rank_lex(
            scores,
            [float(row["precursor_mz"])],
            [str(row["adduct"])],
            ranker._blocked_keys(key),
        )
        return {"true": smi, "scores": scores, "lex": lex}

    packs: list[dict[str, Any]] = []
    t_collect = time.monotonic()
    probe_n = min(8, len(queries))
    for _, row in queries.iloc[:probe_n].iterrows():
        packs.append(_pack_row(row))
    elapsed = time.monotonic() - t_collect
    eta = elapsed / max(probe_n, 1) * len(queries)
    print(f"collect_eta_sec={eta:.1f} after_{probe_n}={elapsed:.1f}", flush=True)
    if eta > 12 * 60 and len(queries) > 300:
        queries = stratified_subset(compounds, 300, SEED)
        subset_rule += f"; downsampled to {len(queries)} after probe ETA"
        print(f"kill_switch_downsample={len(queries)}", flush=True)
        packs = []
        t_collect = time.monotonic()
        start_at = 0
    else:
        start_at = probe_n
    for n_done, (_, row) in enumerate(queries.iloc[start_at:].iterrows(), start=start_at):
        packs.append(_pack_row(row))
        if (n_done + 1) % 50 == 0:
            print(
                f"collected={n_done+1}/{len(queries)} sec={time.monotonic()-t_collect:.1f}",
                flush=True,
            )
    print(f"collect_sec={time.monotonic() - t_collect:.1f} n={len(packs)}", flush=True)

    labels = [p["true"] for p in packs]
    lex_lists = [p["lex"] for p in packs]
    mrr_lex = float(mrr_at_k(lex_lists, labels, k=K))
    print(f"gnps_oof_mrr25_lex={mrr_lex:.6f}", flush=True)

    grid_rows: list[dict[str, Any]] = []
    best: dict[str, Any] | None = None
    for weights in GRID:
        w = normalize_weights(weights)
        preds = [
            rank_fused(
                p["scores"],
                k=K,
                weights=w,
                window_da=ranker.window_da,
                identity_first=True,
                mode="fusion",
            )
            for p in packs
        ]
        score = float(mrr_at_k(preds, labels, k=K))
        row = {"weights": w, "local_mrr25": score}
        grid_rows.append(row)
        print(f"fusion_mrr25={score:.6f} weights={w}", flush=True)
        if best is None or score > float(best["local_mrr25"]) + 1e-12:
            best = row
        elif best is not None and abs(score - float(best["local_mrr25"])) <= 1e-12:
            # Tie: keep a non-zero fingerprint term (novel-isomer Tanimoto) and
            # the higher formula weight (synthetic formula-rerank gate).
            cur = w["formula"] + 0.1 * (1.0 if w["fingerprint"] > 0 else 0.0)
            prev_w = best["weights"]
            prev = float(prev_w["formula"]) + 0.1 * (
                1.0 if float(prev_w["fingerprint"]) > 0 else 0.0
            )
            if cur > prev:
                best = row
    assert best is not None
    winner = dict(best["weights"])
    mrr_fusion = float(best["local_mrr25"])
    print(f"winner_mrr25={mrr_fusion:.6f} winner_weights={winner}", flush=True)

    write_winner_configs(winner)
    result = {
        "parent": "EXP001",
        "child": "child-002",
        "experiment_name": "expA06_ranking_fusion_oof",
        "directed_by": "agent",
        "solid_or_explosive": "solid",
        "model": "library_fusion_weights",
        "k": K,
        "uses_test_labels": False,
        "real_train_downloaded": False,
        "user_has_entered": False,
        "score_kind": "public_gnps_leave_inchikey14_out_mrr25",
        "not_a_leaderboard_score": True,
        "n_library_spectra": n_spectra,
        "n_unique_inchikey14": n_compounds,
        "n_oof_queries": len(packs),
        "subset_rule": subset_rule,
        "local_mrr25_lex_before": mrr_lex,
        "local_mrr25_fusion_after": mrr_fusion,
        "winner_weights": winner,
        "grid": grid_rows,
        "own_public_score": None,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "notes": (
            "Leave-InChIKey14-out on the public GNPS slice: all spectra of the "
            "held-out compound are removed from the searchable spectral library; "
            "one query spectrum remains. Match is InChIKey14 via src/metric.py. "
            "ChEBI formula-isomer extras are allowed (structure index), spectral "
            "identity leak is not. Not a Kaggle LB number."
        ),
    }
    out = HERE / "result_child_002.json"
    write_json(out, result)
    print(f"wrote {out}", flush=True)
    return out


def _patch_fusion_weights(text: str, weights: dict[str, float]) -> str:
    """Replace ranking.fusion scalars without rewriting the rest of config.yaml."""
    out = text
    for key in ("spectral", "formula", "fingerprint", "precursor_delta"):
        pat = f"    {key}: "
        start = out.find(pat)
        if start < 0:
            continue
        line_end = out.find("\n", start)
        if line_end < 0:
            line_end = len(out)
        out = out[:start] + f"    {key}: {float(weights[key])}" + out[line_end:]
    return out


def write_winner_configs(weights: dict[str, float]) -> None:
    cfg_path = ROOT / "config.yaml"
    cfg_path.write_text(
        _patch_fusion_weights(cfg_path.read_text(encoding="utf-8"), weights),
        encoding="utf-8",
    )
    child = {
        "parent": "EXP001",
        "child": "child-002",
        "experiment_name": "expA06_ranking_fusion_oof",
        "directed_by": "agent",
        "description": (
            "Leave-InChIKey14-out fusion-weight sweep on public GNPS "
            "(spectral vs formula vs fingerprint vs precursor delta)."
        ),
        "model": "library_fusion_weights",
        "k": 25,
        "uses_test_labels": False,
        "h02_denovo": "fingerprint_fill",
        "ranking": {
            "mode": "fusion",
            "identity_first": True,
            "fusion": {k: float(weights[k]) for k in ("spectral", "formula", "fingerprint", "precursor_delta")},
        },
        "notes": (
            "Public-library OOF, not a public LB score. Identity MS2 hits stay first. "
            "Do not treat this as a contest MRR."
        ),
    }
    child_path = HERE / "config" / "child-002.yaml"
    child_path.write_text(
        yaml.safe_dump(child, sort_keys=False, default_flow_style=False),
        encoding="utf-8",
    )
    print(f"wrote {cfg_path} and {child_path}", flush=True)


if __name__ == "__main__":
    main()
