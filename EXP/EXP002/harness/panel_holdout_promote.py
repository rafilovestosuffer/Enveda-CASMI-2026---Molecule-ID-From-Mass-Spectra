"""Pick a PubChem-promote threshold on one half of the panel molecules, score the other half.

The split unit is the molecule. The published S>6, pop>=5 rule was fit on all 250
molecules, so its held-out number is contaminated and is only a reference.
Three seeds. Development evidence only: this panel is not the public leaderboard.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from scripts.npx_harness import PANEL_DEFAULTS, Panel, rr

OUT = Path(__file__).with_suffix(".json")
SEEDS = (0, 1, 2)
S_GRID = (4.0, 5.0, 6.0, 7.0, 8.0)
POP_GRID = (0.0, 3.0, 5.0, 8.0)
LIB_DROP_TOL = 0.01


def mrr(panel: Panel, cfg: dict, mols: list[str], mask: str) -> float:
    return float(np.mean([rr(panel.final(mask, m, cfg), "TRUTH") for m in mols]))


def split(mols: list[str], seed: int) -> tuple[list[str], list[str]]:
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(mols))
    cut = len(mols) // 2
    train = [mols[i] for i in order[:cut]]
    test = [mols[i] for i in order[cut:]]
    return train, test


def choose(panel: Panel, train: list[str], tol: float = LIB_DROP_TOL, guard: tuple[str, ...] = ("lib",)) -> dict:
    gentle = {**PANEL_DEFAULTS}
    floors = {mask: mrr(panel, gentle, train, mask) - tol for mask in guard}
    best, best_key = None, None
    for s in S_GRID:
        for pop in POP_GRID:
            cfg = {**PANEL_DEFAULTS, "PROMOTE_S": s, "PROMOTE_POP": pop, "EARLY_S": s - 1}
            if any(mrr(panel, cfg, train, mask) < floors[mask] for mask in guard):
                continue
            key = mrr(panel, cfg, train, "dbdrop")
            if best is None or key > best_key:
                best, best_key = cfg, key
    return best if best is not None else gentle


def pack(panel: Panel, cfg: dict, mols: list[str]) -> dict:
    return {mask: round(mrr(panel, cfg, mols, mask), 4) for mask in ("lib", "nospec", "dbdrop")}


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--tol", type=float, default=LIB_DROP_TOL)
    ap.add_argument("--guard", default="lib")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    guard = tuple(args.guard.split(","))
    panel = Panel()
    published = {**PANEL_DEFAULTS, "PROMOTE_S": 6.0, "PROMOTE_POP": 5.0, "EARLY_S": 5.0}
    gentle = {**PANEL_DEFAULTS}
    rows = []
    for seed in SEEDS:
        train, test = split(panel.mols, seed)
        chosen = choose(panel, train, tol=args.tol, guard=guard)
        rows.append({
            "seed": seed,
            "n_train": len(train),
            "n_test": len(test),
            "chosen_S": chosen.get("PROMOTE_S"),
            "chosen_pop": chosen.get("PROMOTE_POP"),
            "test_chosen": pack(panel, chosen, test),
            "test_published_S6_pop5_contaminated": pack(panel, published, test),
            "test_gentle": pack(panel, gentle, test),
        })

    def col(name: str, mask: str) -> list[float]:
        return [r[name][mask] for r in rows]

    summary = {}
    for name in ("test_chosen", "test_published_S6_pop5_contaminated", "test_gentle"):
        summary[name] = {
            mask: {
                "mean": round(float(np.mean(col(name, mask))), 4),
                "std": round(float(np.std(col(name, mask), ddof=1)), 4),
            }
            for mask in ("lib", "nospec", "dbdrop")
        }
    report = {
        "split_unit": "molecule",
        "guard": list(guard),
        "tol": args.tol,
        "seeds": list(SEEDS),
        "note": (
            "Held-out half only. The published S>6 pop>=5 rule was fit on the full panel, "
            "so that column is contaminated. Not a public leaderboard score."
        ),
        "rows": rows,
        "summary": summary,
    }
    args.out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
