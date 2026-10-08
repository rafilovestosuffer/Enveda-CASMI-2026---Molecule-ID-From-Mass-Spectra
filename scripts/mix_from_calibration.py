"""Fit the hidden-test class mix from own-submit calibration pairs (D-2026-10-09-09).

    python scripts/mix_from_calibration.py EXP/EXP002/harness/calibration_pairs.json [--out reports/mix_fit.json]

Input JSON key "mix_pairs": a list of {"name", "public", "harness": {"lib": x, "nospec": y, "dbdrop": z}} for
kernels that were BOTH submitted and replayed on every harness class (same code, same knobs). The first entry is
the reference. Model: public_v - public_ref = s * sum_k w_k * (h_vk - h_refk), w on the simplex, s > 0
(a domain-shift slope). Fit by a grid over s with simplex least squares for w. With fewer than 3 informative
pairs the system is underdetermined and the script says so instead of printing weights.
Public-score noise is about +-0.02 per submit (+-0.01 for a paired difference), so report the residuals.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.test_mix import simplex_lstsq  # noqa: E402

CLASSES = ["lib", "nospec", "dbdrop"]


def fit(pairs: list[dict]) -> dict:
    ref = pairs[0]
    rows = pairs[1:]
    if len(rows) < 2:
        return dict(status="underdetermined", n_pairs=len(rows), need=">= 2 non-reference pairs (3 submits)")
    dh = np.array([[r["harness"][k] - ref["harness"][k] for k in CLASSES] for r in rows], float)
    dp = np.array([r["public"] - ref["public"] for r in rows], float)
    if np.linalg.matrix_rank(dh) < min(len(rows), 2):
        return dict(status="degenerate", n_pairs=len(rows), note="harness deltas are collinear; pick knobs that move "
                    "different classes")
    best = None
    for s in np.linspace(0.1, 2.0, 96):
        w = simplex_lstsq(s * dh, dp)
        res = dp - s * dh @ w
        sse = float(res @ res)
        if best is None or sse < best[0]:
            best = (sse, s, w, res)
    sse, s, w, res = best
    return dict(status="ok", n_pairs=len(rows), slope=round(float(s), 3),
                mix={k: round(float(v), 3) for k, v in zip(CLASSES, w)},
                residuals={r["name"]: round(float(e), 4) for r, e in zip(rows, res)}, rmse=round(float(np.sqrt(sse / len(rows))), 4),
                note="residual rmse near 0.01 is at the public-noise floor")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairs", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "reports" / "mix_fit.json")
    a = ap.parse_args(argv)
    pairs = json.loads(a.pairs.read_text(encoding="utf-8")).get("mix_pairs", [])
    res = fit(pairs) if pairs else dict(status="no pairs")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
