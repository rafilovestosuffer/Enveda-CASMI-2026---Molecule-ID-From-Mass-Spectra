"""Calibration gate between a harness and known public leaderboard scores.

A row counts only when it is the same method measured both ways. The go/no-go
(D-2026-10-09-04) is at least five such rows, the same sign on harness and
public deltas for at least 80% of comparisons whose public gap exceeds 0.01,
and a positive slope of public score on harness score. Spearman is reported
and is not the pass rule.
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


def _slope(harness, public) -> float:
    x = np.asarray(harness, dtype=np.float64)
    y = np.asarray(public, dtype=np.float64)
    xc = x - x.mean()
    var = float((xc ** 2).sum())
    if var == 0.0:
        return 0.0
    return float((xc * (y - y.mean())).sum() / var)


def _sign_rate(harness, public, min_public_gap: float = 0.01) -> tuple[float | None, int]:
    h = np.asarray(harness, dtype=np.float64)
    p = np.asarray(public, dtype=np.float64)
    agree = 0
    considered = 0
    for i in range(len(h)):
        for j in range(i + 1, len(h)):
            dp = p[i] - p[j]
            if abs(dp) <= min_public_gap:
                continue
            considered += 1
            dh = h[i] - h[j]
            if dh == 0.0 or (dh > 0) != (dp > 0):
                continue
            agree += 1
    if considered == 0:
        return None, 0
    return agree / considered, considered


def assess(pairs: list[dict], min_n: int = 5, min_sign: float = 0.8) -> dict:
    usable = [
        p for p in pairs
        if p.get("same_method") and p.get("harness") is not None and p.get("public_lb") is not None
    ]
    if len(usable) < min_n:
        return {
            "n": len(usable),
            "rho": None,
            "sign_rate": None,
            "slope": None,
            "passes": False,
            "reason": f"need at least {min_n} same-method pairs, have {len(usable)}",
        }
    h = [p["harness"] for p in usable]
    p = [p["public_lb"] for p in usable]
    rho = spearman(h, p)
    rate, n_cmp = _sign_rate(h, p)
    slope = _slope(h, p)
    ok = rate is not None and rate >= min_sign and slope > 0
    if ok:
        reason = "ok"
    elif rate is None:
        reason = "no public gaps above 0.01"
    elif rate < min_sign:
        reason = f"sign agreement {rate:.2f} on {n_cmp} comparisons is below {min_sign}"
    else:
        reason = f"slope {slope:.3f} is not positive"
    return {
        "n": len(usable),
        "rho": round(rho, 4),
        "sign_rate": None if rate is None else round(rate, 4),
        "n_comparisons": n_cmp,
        "slope": round(slope, 4),
        "passes": ok,
        "reason": reason,
    }
