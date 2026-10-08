"""Estimate the hidden-test class mix (lib / nospec / dbdrop) without labels.

PARKED (D-2026-10-09-09): the visible test.parquet is a placeholder made of enveda-180 train rows, so it is not a
valid --target. The hidden test only exists inside the scoring rerun. The mix now comes from own-submit calibration
pairs. Keep this script for any future label-free test-like target.

Inputs are stage dumps (`stage_cache/` folders with base.json and pc.json) written by kernels with DUMP_STAGES on:
  --ref CLASS=DIR   one or more reference dumps whose class is known by construction (validation masks)
  --target DIR      a dump of the visible test run (no labels are read from it)

Per molecule the script builds label-free features from the pipeline's own outputs:
  lib_max     best library spectral similarity (base[mid][2])
  s_top       top engine-1 ranker score (base[mid][3][0])
  s_gap       ranker score gap, rank 1 minus rank 2
  pc_rel      PubChem top f.z minus best pool f.z (pc[mid]); large when the answer is likely outside the pool
  n_base      number of engine-1 candidates

Two estimators, reported side by side:
  nnls  least squares over the probability simplex on quantile-binned joint histograms (lib_max x pc_rel x s_top)
  em    Saerens-Latinne-Decaestecker EM prior adjustment on a class-balanced multinomial logistic model fit on
        the references
Numpy only (the local venv has no scipy / sklearn).
Both get a bootstrap CI that resamples target molecules and reference molecules.

Caveat written into the report: the reference populations (NPX / FS) can differ from the test in ways other than
class, so the weights are an estimate of the mix *as seen through these features*. Agreement between the two
estimators is the sanity check. No labels, SMILES or spectra are printed or written; only aggregate numbers.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ["lib_max", "s_top", "s_gap", "pc_rel", "n_base"]
HIST_FEATURES = ["lib_max", "pc_rel", "s_top"]
REL_CAP = 2000.0  # pc_rel when the PubChem list is present but no pool f.z exists


def _f(x, default=np.nan) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return v if np.isfinite(v) else default


def load_features(stage_dir: Path) -> np.ndarray:
    """Return an (n_molecules, len(FEATURES)) array from base.json / pc.json. Never reads val_labels.csv."""
    stage_dir = Path(stage_dir)
    base = json.loads((stage_dir / "base.json").read_text(encoding="utf-8"))
    pc_path = stage_dir / "pc.json"
    pc = json.loads(pc_path.read_text(encoding="utf-8")) if pc_path.exists() else {}
    rows = []
    for mid, v in base.items():
        lib_max = _f(v[2], 0.0) if len(v) > 2 else 0.0
        scores = [s for s in (v[3] if len(v) > 3 and isinstance(v[3], list) else []) if _f(s) == _f(s)]
        s_top = _f(scores[0]) if scores else np.nan
        s_gap = _f(scores[0]) - _f(scores[1]) if len(scores) > 1 else np.nan
        n_base = float(len(v[0])) if v and isinstance(v[0], list) else 0.0
        p = pc.get(mid) or {}
        top = p.get("fz_top") if p.get("fz_top") is not None else (p.get("pc_fz") or [None])[0]
        bp = p.get("best_pool_fz")
        if top is None:
            pc_rel = np.nan
        elif bp is None or not np.isfinite(_f(bp)):
            pc_rel = REL_CAP
        else:
            pc_rel = _f(top) - _f(bp)
        rows.append([lib_max, s_top, s_gap, pc_rel, n_base])
    return np.asarray(rows, dtype=np.float64)


def _impute(x: np.ndarray, med: np.ndarray) -> np.ndarray:
    x = x.copy()
    bad = ~np.isfinite(x)
    x[bad] = np.take(med, np.where(bad)[1])
    return x


def _bin_edges(pooled: np.ndarray, n_bins: int) -> list[np.ndarray]:
    edges = []
    for j in range(pooled.shape[1]):
        col = pooled[:, j]
        q = np.unique(np.quantile(col, np.linspace(0, 1, n_bins + 1)[1:-1]))
        edges.append(q)
    return edges


def _hist(x: np.ndarray, edges: list[np.ndarray]) -> np.ndarray:
    idx = np.zeros(len(x), dtype=np.int64)
    mult = 1
    for j, e in enumerate(edges):
        idx += np.searchsorted(e, x[:, j], side="right") * mult
        mult *= len(e) + 1
    h = np.bincount(idx, minlength=mult).astype(np.float64)
    return h / max(h.sum(), 1.0)


def _simplex_project(v: np.ndarray) -> np.ndarray:
    """Euclidean projection onto {w >= 0, sum w = 1} (Duchi et al. 2008)."""
    u = np.sort(v)[::-1]
    css = np.cumsum(u)
    k = np.arange(1, len(v) + 1)
    rho = np.nonzero(u * k > css - 1)[0][-1]
    theta = (css[rho] - 1) / (rho + 1)
    return np.maximum(v - theta, 0.0)


def simplex_lstsq(a: np.ndarray, b: np.ndarray, iters: int = 5000) -> np.ndarray:
    """min ||a w - b||^2 over the probability simplex, by projected gradient (numpy only)."""
    w = np.full(a.shape[1], 1.0 / a.shape[1])
    step = 1.0 / max(np.linalg.norm(a, 2) ** 2, 1e-12)
    for _ in range(iters):
        w_new = _simplex_project(w - step * (a.T @ (a @ w - b)))
        if np.abs(w_new - w).max() < 1e-10:
            return w_new
        w = w_new
    return w


def nnls_mix(refs: dict[str, np.ndarray], target: np.ndarray, n_bins: int = 4) -> np.ndarray:
    cols = [FEATURES.index(f) for f in HIST_FEATURES]
    pooled = np.vstack([r[:, cols] for r in refs.values()] + [target[:, cols]])
    edges = _bin_edges(pooled, n_bins)
    a = np.stack([_hist(r[:, cols], edges) for r in refs.values()], axis=1)
    b = _hist(target[:, cols], edges)
    return simplex_lstsq(a, b)


def _softmax_fit(x: np.ndarray, y: np.ndarray, sw: np.ndarray, n_cls: int, l2: float = 1e-2,
                 iters: int = 3000, lr: float = 0.5) -> np.ndarray:
    """Weighted multinomial logistic regression by full-batch gradient descent. Returns (d+1, n_cls) weights."""
    xb = np.hstack([x, np.ones((len(x), 1))])
    w = np.zeros((xb.shape[1], n_cls))
    yo = np.eye(n_cls)[y]
    sw = sw / sw.sum()
    for _ in range(iters):
        z = xb @ w
        z -= z.max(1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(1, keepdims=True)
        g = xb.T @ ((p - yo) * sw[:, None]) + l2 * np.vstack([w[:-1], np.zeros((1, n_cls))])
        w -= lr * g
    return w


def _softmax_predict(w: np.ndarray, x: np.ndarray) -> np.ndarray:
    z = np.hstack([x, np.ones((len(x), 1))]) @ w
    z -= z.max(1, keepdims=True)
    p = np.exp(z)
    return p / p.sum(1, keepdims=True)


def em_mix(refs: dict[str, np.ndarray], target: np.ndarray, iters: int = 200, tol: float = 1e-8) -> np.ndarray:
    names = list(refs)
    x = np.vstack([refs[k] for k in names])
    y = np.concatenate([np.full(len(refs[k]), i) for i, k in enumerate(names)])
    # balanced fit so the model's training prior is uniform; EM then adjusts to the target prior
    sw = np.concatenate([np.full(len(refs[k]), len(x) / (len(names) * len(refs[k]))) for k in names])
    mu, sd = x.mean(0), x.std(0) + 1e-9
    wts = _softmax_fit((x - mu) / sd, y, sw, len(names))
    p = _softmax_predict(wts, (target - mu) / sd)
    train_prior = np.full(len(names), 1.0 / len(names))
    w = train_prior.copy()
    for _ in range(iters):
        q = p * (w / train_prior)
        q /= q.sum(1, keepdims=True)
        w_new = q.mean(0)
        if np.abs(w_new - w).max() < tol:
            w = w_new
            break
        w = w_new
    return w


def estimate(refs: dict[str, np.ndarray], target: np.ndarray, n_boot: int = 200, seed: int = 0) -> dict:
    pooled = np.vstack(list(refs.values()) + [target])
    med = np.nanmedian(pooled, axis=0)
    med = np.where(np.isfinite(med), med, 0.0)
    refs = {k: _impute(v, med) for k, v in refs.items()}
    target = _impute(target, med)
    point = {"nnls": nnls_mix(refs, target), "em": em_mix(refs, target)}
    rng = np.random.default_rng(seed)
    boots = {"nnls": [], "em": []}
    for _ in range(n_boot):
        rb = {k: v[rng.integers(0, len(v), len(v))] for k, v in refs.items()}
        tb = target[rng.integers(0, len(target), len(target))]
        boots["nnls"].append(nnls_mix(rb, tb))
        boots["em"].append(em_mix(rb, tb))
    out = {"classes": list(refs), "n_ref": {k: int(len(v)) for k, v in refs.items()}, "n_target": int(len(target)),
           "features": FEATURES, "hist_features": HIST_FEATURES, "estimators": {}}
    for name in point:
        b = np.asarray(boots[name])
        out["estimators"][name] = {
            c: {"w": round(float(point[name][i]), 4),
                "ci95": [round(float(np.quantile(b[:, i], 0.025)), 4), round(float(np.quantile(b[:, i], 0.975)), 4)]}
            for i, c in enumerate(refs)}
    gap = float(np.abs(point["nnls"] - point["em"]).max())
    out["max_estimator_gap"] = round(gap, 4)
    out["agree"] = gap <= 0.10
    out["mix"] = {c: round(float((point["nnls"][i] + point["em"][i]) / 2), 4) for i, c in enumerate(refs)}
    return out


def write_report(res: dict, path: Path) -> None:
    lines = ["# Test class-mix estimate", "",
             "Label-free estimate from pipeline features (`scripts/test_mix.py`). Not a leaderboard score.", "",
             f"Target molecules: {res['n_target']}. References: "
             + ", ".join(f"{k} {v}" for k, v in res["n_ref"].items()) + ".", "",
             "| class | NNLS w (95% CI) | EM w (95% CI) | mix used by harness |", "| --- | --- | --- | --- |"]
    for c in res["classes"]:
        a, b = res["estimators"]["nnls"][c], res["estimators"]["em"][c]
        lines.append(f"| {c} | {a['w']:.3f} ({a['ci95'][0]:.3f}–{a['ci95'][1]:.3f}) | "
                     f"{b['w']:.3f} ({b['ci95'][0]:.3f}–{b['ci95'][1]:.3f}) | {res['mix'][c]:.3f} |")
    lines += ["", f"Max gap between estimators: {res['max_estimator_gap']:.3f} "
              f"({'agree' if res['agree'] else 'DISAGREE: do not use the mix until the reference dumps are fixed'}).",
              "", "Caveat: references (NPX / FS) can differ from the test beyond class; this is the mix as seen through "
              "these features."]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", action="append", required=True, help="CLASS=STAGE_DIR (repeat per class)")
    ap.add_argument("--target", type=Path, required=True, help="stage dir of the visible-test run")
    ap.add_argument("--boot", type=int, default=200)
    ap.add_argument("--out", type=Path, default=ROOT / "reports" / "test_mix.json")
    ap.add_argument("--md", type=Path, default=ROOT / "reports" / "test_mix.md")
    args = ap.parse_args(argv)
    refs = {}
    for item in args.ref:
        if "=" not in item:
            ap.error(f"--ref needs CLASS=DIR, got {item!r}")
        k, d = item.split("=", 1)
        refs[k] = load_features(Path(d))
    if len(refs) < 2:
        ap.error("need at least two reference classes")
    res = estimate(refs, load_features(args.target), n_boot=args.boot)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    write_report(res, args.md)
    print(json.dumps({"mix": res["mix"], "agree": res["agree"], "gap": res["max_estimator_gap"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
