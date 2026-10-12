"""Forward-model value on HOLD-180 PubChem candidates (output of kernel rafiurrahman01/enveda-exp002-fwd-hold).

    python EXP/EXP002/harness/fwd_hold_eval.py --dir <downloaded kernel output> [--truth taut|dump] [--B 2000]
                                               [--spec-match-only] [--out PATH]

Per molecule the base list L = the top-25 PubChem candidates by f.z (base 'fz') or by the production popularity
order z(f.z) + 0.25 (lsid + lpmid) (base 'prod'). Fused score = z(base score) + a z(ICE) + b z(GLACIER) + c z(E1),
z = (x - mean) / std(ddof=1) over the non-missing members, missing -> 0, < 2 values or std 0 -> 0 (= fuse._z).
  within : production re-rank (gl_fuse.rerank_multi): same-formula groups inside L re-sorted in their own slots,
           only groups with >= 2 members of which >= 2 are scored by one model; ties on a 1e-9 grid when >= 2 models act
  cross  : the whole of L re-sorted by the fused score (z over L)
MRR@25 and top-1 over ALL molecules (rr 0 when the truth is not in L), deduplicated by metric key in the new order.
Metric key = tautomer-canonical InChIKey14, computed in the kernel with RDKit 2026.03.3 exactly as
scripts/npx_harness.py::_taut_key (column taut_key; truth = taut keys of the molecule's normalized_smiles). --truth dump
uses the dump's is_truth (dump key == split key or same InChIKey14) instead.
Paired bootstrap 95% CI of the MRR difference vs the unchanged base list, by molecule. Splits: polarity of the query
spectra (pos / neg / mixed) and is_np. The fixed variants are fixed here, before any result was seen; the weight-grid
maxima are post-hoc (selected on the same molecules) and labelled so. Prints aggregate numbers only.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

TOPK = 25
GRID = [0.0, 0.25, 0.5, 1.0, 2.0]
FIXED = [  # (name, {model: weight}); pre-registered before the first result
    ("ice 0.5", {"ice": 0.5}), ("ice 1", {"ice": 1.0}),
    ("gl 0.5", {"gl": 0.5}), ("gl 1", {"gl": 1.0}), ("gl_mh 1", {"gl_mh": 1.0}),
    ("e1 0.5", {"e1": 0.5}), ("e1 1", {"e1": 1.0}), ("e1_mh 1", {"e1_mh": 1.0}), ("e1_neg 1", {"e1_neg": 1.0}),
    ("ice 1 + gl_mh 1 (c009)", {"ice": 1.0, "gl_mh": 1.0}), ("ice 1 + gl 1", {"ice": 1.0, "gl": 1.0}),
    ("ice 1 + e1 1", {"ice": 1.0, "e1": 1.0}), ("ice 1 + gl 1 + e1 1", {"ice": 1.0, "gl": 1.0, "e1": 1.0}),
]


# ------------------------------------------------------------------------------------------------ scores ----------
def load_json(p: Path) -> dict | None:
    return json.loads(p.read_text()) if p.exists() else None


def by_adduct_mean(by: dict, counts: dict, keep) -> dict:
    """{mid: {smiles: score}} from {mid: {adduct: {smiles: score}}}: mean over the kept adducts weighted by the number
    of query spectra of that adduct, over the adducts that have a score for that candidate."""
    out = {}
    for mid, per in by.items():
        acc = {}
        for ad, sc in per.items():
            if not keep(ad) or not sc:
                continue
            w = float(counts.get(mid, {}).get(ad, 0))
            for s, v in sc.items():
                if v is None or not math.isfinite(float(v)) or w <= 0:
                    continue
                a = acc.setdefault(s, [0.0, 0.0])
                a[0] += w * float(v); a[1] += w
        out[mid] = {s: a[0] / a[1] for s, a in acc.items() if a[1] > 0}
    return out


def load_models(d: Path, counts: dict) -> dict[str, dict]:
    models = {}
    for name, f in (("ice", "ice"), ("gl", "gl"), ("e1", "gl_e1")):
        comb = load_json(d / f"{f}.json")
        if comb is not None:
            models[name] = comb
        by = load_json(d / f"{f}_by_adduct.json")
        if by is None:
            continue
        if name in ("gl", "e1"):
            models[f"{name}_mh"] = by_adduct_mean(by, counts, lambda a: a == "[M+H]+")
        if name == "e1":
            models["e1_neg"] = by_adduct_mean(by, counts, lambda a: a.endswith("-"))
            models["e1_pos"] = by_adduct_mean(by, counts, lambda a: a.endswith("+"))
    return models


# ------------------------------------------------------------------------------------------------ re-rank ---------
def zs(v: np.ndarray) -> np.ndarray:
    ok = np.isfinite(v)
    if ok.sum() < 2:
        return np.zeros(len(v))
    x = v[ok]
    sd = x.std(ddof=1)
    if not sd > 0:
        return np.zeros(len(v))
    out = np.zeros(len(v))
    out[ok] = (x - x.mean()) / sd
    return out


def order_cross(base: np.ndarray, cols: list[tuple[np.ndarray, float]]) -> np.ndarray:
    s = zs(base)
    for v, w in cols:
        if w:
            s = s + w * zs(v)
    return np.argsort(-s, kind="stable")


def order_within(base: np.ndarray, forms: list, cols: list[tuple[np.ndarray, float]], tie_eps: float = 1e-9):
    """= gl_fuse.rerank_multi(top_n=len(L), min_covered=2) on the base order."""
    n = len(base)
    order = np.arange(n)
    use = [(v, w) for v, w in cols if w]
    if not use:
        return order
    groups = {}
    for i in range(n):
        groups.setdefault(forms[i], []).append(i)
    for idx in groups.values():
        if len(idx) < 2:
            continue
        idx = np.asarray(idx)
        cv = [(v[idx], w) for v, w in use]
        if not any(np.isfinite(x).sum() >= 2 for x, _ in cv):
            continue
        fused = zs(base[idx])
        n_act = 0
        for x, w in cv:
            if np.isfinite(x).sum() >= 2:
                fused = fused + w * zs(x)
                n_act += 1
        if n_act >= 2 and tie_eps > 0:
            fused = np.round(fused / tie_eps)
        new = idx[np.argsort(-fused, kind="stable")]
        order[idx] = new
    return order


def rr_of(order: np.ndarray, truth: np.ndarray, keys: list) -> float:
    seen, p = set(), 0
    for i in order:
        k = keys[i] if keys[i] is not None else ("_row", i)
        if k in seen:
            continue
        seen.add(k)
        p += 1
        if truth[i]:
            return 1.0 / p
    return 0.0


# ------------------------------------------------------------------------------------------------ main ------------
def build_lists(C: pd.DataFrame, mols: pd.DataFrame, models: dict, base: str, truth_col: str) -> list[dict]:
    rk = "rank_fz" if base == "fz" else "rank_prod"
    sc = "fz" if base == "fz" else "prod"
    grp = {m: g for m, g in C[C[rk] < TOPK].sort_values(["mid", rk]).groupby("mid", sort=False)}
    out = []
    for m in mols.mid:
        g = grp.get(m)
        if g is None or not len(g):
            out.append(dict(mid=m, n=0))
            continue
        smis = g.smiles.tolist()
        mv = {}
        for name, d in models.items():
            dm = d.get(m) or {}
            mv[name] = np.array([float(dm[s]) if dm.get(s) is not None else np.nan for s in smis])
        out.append(dict(mid=m, n=len(g), base=g[sc].to_numpy(np.float64), forms=g.formula.tolist(),
                        keys=g.taut_key.where(g.taut_key.notna(), None).tolist(),
                        truth=g[truth_col].to_numpy(bool), mv=mv))
    return out


def evaluate(lists: list[dict], weights: dict, mode: str) -> np.ndarray:
    rr = np.zeros(len(lists))
    for j, L in enumerate(lists):
        if not L["n"]:
            continue
        cols = [(L["mv"][k], w) for k, w in weights.items() if k in L["mv"]]
        o = order_cross(L["base"], cols) if mode == "cross" else order_within(L["base"], L["forms"], cols)
        rr[j] = rr_of(o, L["truth"], L["keys"])
    return rr


def ci(d: np.ndarray, B: int, seed: int = 0) -> tuple[float, float]:
    if len(d) == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    means = np.empty(B)
    for b0 in range(0, B, 250):
        idx = rng.integers(0, len(d), (min(250, B - b0), len(d)))
        means[b0:b0 + len(idx)] = d[idx].mean(1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", required=True)
    ap.add_argument("--truth", choices=["taut", "dump"], default="taut")
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--spec-match-only", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    d = Path(a.dir)
    mols = pd.read_parquet(d / "mols.parquet")
    C = pd.read_parquet(d / "cands.parquet")
    meta = load_json(d / "meta.json") or {}
    if a.spec_match_only:
        mols = mols[mols.spec_match.astype(bool)]
    mols = mols.sort_values("sel_rank").reset_index(drop=True)
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = load_models(d, counts)
    truth_col = "is_truth_taut" if a.truth == "taut" else "is_truth"
    splits = {"all": np.ones(len(mols), bool)}
    for p in ("pos", "neg", "mixed"):
        splits[p] = (mols.polarity == p).to_numpy()
    if "is_np" in mols:
        splits["np"] = mols.is_np.fillna(False).astype(bool).to_numpy()
        splits["non-np"] = ~splits["np"]
    print(f"molecules {len(mols)} | spec_match {int(mols.spec_match.sum())} | truth key: "
          f"{'taut_key (npx_harness._taut_key)' if a.truth == 'taut' else 'dump is_truth'} | models "
          f"{sorted(models)} | kernel status {meta.get('status')}")
    print("splits n:", {k: int(v.sum()) for k, v in splits.items()})
    res = dict(n=len(mols), truth=a.truth, status=meta.get("status"), bases={})
    for base in ("fz", "prod"):
        if ("rank_prod" not in C) and base == "prod":
            continue
        lists = build_lists(C, mols, models, base, truth_col)
        n_in = sum(bool(L["n"]) and bool(L["truth"].any()) for L in lists)
        n_grp = 0
        for L in lists:
            if L["n"] and L["truth"].any():
                f = L["forms"][int(np.argmax(L["truth"]))]
                n_grp += sum(x == f for x in L["forms"]) >= 2
        cov = {}
        for k in models:
            tot = sum(L["n"] for L in lists if L["n"])
            sc = sum(int(np.isfinite(L["mv"][k]).sum()) for L in lists if L["n"])
            cov[k] = dict(cand_frac=round(sc / max(tot, 1), 3),
                          mols_ge2=int(sum(L["n"] and np.isfinite(L["mv"][k]).sum() >= 2 for L in lists)))
        r0 = evaluate(lists, {}, "cross")
        print(f"\n=== base {base}: MRR@25 {r0.mean():.4f} | top-1 {(r0 == 1).mean():.4f} | truth in top-25 "
              f"{n_in}/{len(lists)} | truth in a same-formula group of >= 2: {n_grp}")
        print("coverage (fraction of list candidates scored; molecules with >= 2 scored):", cov)
        rb = dict(mrr=float(r0.mean()), top1=float((r0 == 1).mean()), truth_in_list=n_in, truth_in_group=n_grp,
                  coverage=cov, fixed={}, grid_top={})
        for mode in ("within", "cross"):
            print(f"-- {mode}: variant | MRR | top-1 | dMRR [95% CI] | dMRR by split")
            for name, w in FIXED:
                if not all(k in models for k in w):
                    continue
                r = evaluate(lists, w, mode)
                dd = r - r0
                lo, hi = ci(dd, a.B)
                sp = {k: round(float(dd[v].mean()), 4) if v.any() else None for k, v in splits.items() if k != "all"}
                print(f"   {name:24s} {r.mean():.4f} {(r == 1).mean():.4f} {dd.mean():+.4f} [{lo:+.4f}, {hi:+.4f}] {sp}")
                rb["fixed"][f"{mode}|{name}"] = dict(mrr=float(r.mean()), top1=float((r == 1).mean()),
                                                     d=float(dd.mean()), ci=[lo, hi], split=sp)
            gm = [k for k in ("ice", "gl", "e1") if k in models]
            rows = []
            for ws in itertools.product(GRID, repeat=len(gm)):
                if not any(ws):
                    continue
                r = evaluate(lists, dict(zip(gm, ws)), mode)
                rows.append((float(r.mean()), dict(zip(gm, ws)), r))
            rows.sort(key=lambda x: -x[0])
            print(f"   grid over {gm} x {GRID}: top 3 (POST-HOC, selected on these molecules)")
            for m_, w, r in rows[:3]:
                dd = r - r0
                lo, hi = ci(dd, a.B)
                print(f"   {str(w):40s} {m_:.4f} {(r == 1).mean():.4f} {dd.mean():+.4f} [{lo:+.4f}, {hi:+.4f}]")
            rb["grid_top"][mode] = [dict(w=w, mrr=m_, d=float((r - r0).mean())) for m_, w, r in rows[:10]]
        res["bases"][base] = rb
    out = Path(a.out) if a.out else d / "fwd_hold_eval.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print("\nwrote", out)


if __name__ == "__main__":
    main()
