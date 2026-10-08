"""Spearman check between a harness and known public leaderboard scores.

A pair counts only when it is the same method measured both ways. Fewer than
five such pairs is not a calibration, even if the available pairs line up.
"""

from __future__ import annotations

import numpy as np


def rankdata(values) -> np.ndarray:
    a = np.asarray(values, dtype=np.float64)
    order = np.argsort(a, kind="mergesort")
    ranks = np.empty(len(a), dtype=np.float64)
    sorted_a = a[order]
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and sorted_a[j + 1] == sorted_a[i]:
            j += 1
        average = (i + j) / 2.0
        for k in range(i, j + 1):
            ranks[order[k]] = average
        i = j + 1
    return ranks


def spearman(left, right) -> float:
    x = np.asarray(left, dtype=np.float64)
    y = np.asarray(right, dtype=np.float64)
    if len(x) != len(y) or len(x) < 3:
        raise ValueError("Spearman needs at least 3 paired values of equal length")
    rx = rankdata(x) - rankdata(x).mean()
    ry = rankdata(y) - rankdata(y).mean()
    denom = float(np.sqrt((rx ** 2).sum() * (ry ** 2).sum()))
    if denom == 0.0:
        return 0.0
    return float((rx * ry).sum() / denom)


def assess(pairs: list[dict], min_n: int = 5, min_rho: float = 0.8) -> dict:
    usable = [
        p for p in pairs
        if p.get("same_method") and p.get("harness") is not None and p.get("public_lb") is not None
    ]
    if len(usable) < min_n:
        return {
            "n": len(usable),
            "rho": None,
            "passes": False,
            "reason": f"need at least {min_n} same-method pairs, have {len(usable)}",
        }
    rho = spearman([p["harness"] for p in usable], [p["public_lb"] for p in usable])
    return {
        "n": len(usable),
        "rho": round(rho, 4),
        "passes": bool(rho >= min_rho),
        "reason": "ok" if rho >= min_rho else f"rho {rho:.4f} is below {min_rho}",
    }
