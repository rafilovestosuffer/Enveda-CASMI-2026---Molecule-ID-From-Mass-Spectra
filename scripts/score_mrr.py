"""Score a prediction CSV against a labels table with local MRR@25."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.io_utils import discover_columns, load_config, read_table  # noqa: E402
from src.metric import mrr_at_k, parse_ranked_smiles  # noqa: E402


def score(pred_path: Path, labels_path: Path, k: int = 25) -> float:
    pred = read_table(pred_path)
    labels = read_table(labels_path)
    cfg = load_config()
    pcols = discover_columns(pred, cfg)
    lcols = discover_columns(labels, cfg)
    pid = pcols["id"] or pred.columns[0]
    lid = lcols["id"] or labels.columns[0]
    psmiles = pcols["smiles"] or pred.columns[1]
    lsmiles = lcols["smiles"]
    if lsmiles is None:
        raise ValueError(f"labels need a SMILES column, discovered={lcols}")
    left = labels[[lid, lsmiles]].rename(columns={lid: "id", lsmiles: "true_smiles"})
    right = pred[[pid, psmiles]].rename(columns={pid: "id", psmiles: "pred_smiles"})
    merged = left.merge(right, on="id", how="inner")
    if merged.empty:
        raise ValueError("no overlapping ids between pred and labels")
    pred_lists = [parse_ranked_smiles(x, k=k) for x in merged["pred_smiles"]]
    true_list = merged["true_smiles"].astype(str).tolist()
    return mrr_at_k(pred_lists, true_list, k=k)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local MRR@25 (no leaderboard).")
    parser.add_argument("--pred", required=True, type=Path)
    parser.add_argument("--labels", required=True, type=Path)
    parser.add_argument("--k", type=int, default=25)
    args = parser.parse_args(argv)
    value = score(args.pred, args.labels, k=args.k)
    print(f"MRR@{args.k}={value:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
