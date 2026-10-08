"""Mass-window negatives for FPNet training.

The public fold-safe trainer contrasts the true structure with random pool rows.
The metric only ranks structures inside a 10 ppm window, so those random rows are
the wrong contrast. This sampler draws the other rows from that window.
"""

from __future__ import annotations

import numpy as np

PPM = 10e-6


def window_negatives(pmass: np.ndarray, pos: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    pos = np.asarray(pos, dtype=np.int64)
    out = np.empty((len(pos), k), dtype=np.int64)
    n = len(pmass)
    for i, pid in enumerate(pos):
        pid = int(pid)
        mass = float(pmass[pid])
        tol = abs(mass) * PPM
        lo = int(np.searchsorted(pmass, mass - tol, side="left"))
        hi = int(np.searchsorted(pmass, mass + tol, side="right"))
        choices = np.arange(lo, hi)
        choices = choices[choices != pid]
        if len(choices) >= k:
            out[i] = rng.choice(choices, k, replace=False)
            continue
        pool = np.delete(np.arange(n), pid)
        if len(choices) == 0:
            out[i] = rng.choice(pool, k, replace=k > len(pool))
        else:
            rest = pool[~np.isin(pool, choices)]
            need = k - len(choices)
            extra = rng.choice(rest, need, replace=need > len(rest))
            out[i] = np.concatenate([choices, extra])
    return out
