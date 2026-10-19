"""Frozen CPU-only aggregation study; see reports/codex_research_2026-10-16/adduct_preregister.md.

Only aggregate results leave this process. Never modifies a kernel or submission queue.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import fwd_hold_eval as F

ROOT = Path(__file__).resolve().parents[3]
HALVES = ["enveda-exp002-fwd-hold", "enveda-exp002-fwd-hold-h180"]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def equal_mean(per):
    acc = {}
    for scores in per.values():
        for key, val in (scores or {}).items():
            if val is not None and np.isfinite(float(val)):
                acc.setdefault(key, []).append(float(val))
    return {key: float(np.mean(values)) for key, values in acc.items()}


def normalized_mean(per, smiles, forms):
    """Equal adduct votes after within-formula normalization; missing stays missing.

    A constant/one-member adduct group supplies no discriminative evidence.
    """
    groups = {}
    for i, form in enumerate(forms):
        groups.setdefault(form, []).append(i)
    scores = []
    for values in per.values():
        raw = np.array([float(values[s]) if values.get(s) is not None else np.nan for s in smiles])
        z = np.full(len(smiles), np.nan)
        for idx in groups.values():
            idx = np.asarray(idx)
            good = idx[np.isfinite(raw[idx])]
            if len(good) >= 2 and raw[good].std(ddof=1) > 0:
                z[good] = F.zs(raw[good])
        scores.append(z)
    result = {}
    if scores:
        a = np.asarray(scores)
        for i, s in enumerate(smiles):
            finite = a[:, i][np.isfinite(a[:, i])]
            if len(finite):
                result[s] = float(finite.mean())
    return result


def parity(saved, reconstructed, tol=1e-6):
    missing = 0
    errors = []
    for mid in set(saved) | set(reconstructed):
        a, b = saved.get(mid) or {}, reconstructed.get(mid) or {}
        for key in set(a) | set(b):
            x, y = a.get(key), b.get(key)
            fx = x is not None and np.isfinite(float(x))
            fy = y is not None and np.isfinite(float(y))
            if fx != fy:
                missing += 1
            elif fx:
                errors.append(abs(float(x) - float(y)))
    maxerr = max(errors, default=0.0)
    return dict(passed=bool(errors and not missing and maxerr <= tol),
                finite_pairs=len(errors), missing_mismatches=missing, max_absolute_error=maxerr, tolerance=tol)


def compare(base, new, identities):
    delta = new - base
    # Keep repeat identities together; do not count multiple queries as independent evidence.
    clustered = pd.Series(delta).groupby(np.asarray(identities)).mean().to_numpy()
    lo, hi = F.ci(clustered, 5000, seed=75)
    return dict(n=len(delta), unique_identities=len(clustered), reference_mrr=float(base.mean()),
                variant_mrr=float(new.mean()), delta=float(delta.mean()), identity_mean_delta=float(clustered.mean()),
                ci=[lo, hi], wins=int((delta > 1e-12).sum()), losses=int((delta < -1e-12).sum()),
                reference_top1=float((base == 1).mean()), variant_top1=float((new == 1).mean()))


def run_half(directory):
    mols = pd.read_parquet(directory / "mols.parquet").sort_values("sel_rank").reset_index(drop=True)
    cands = pd.read_parquet(directory / "cands.parquet")
    if len(mols) != 1200 or mols.mid.nunique() != 1200 or mols.truth_taut.isna().any():
        raise ValueError("Expected 1200 unique query IDs and nonmissing official truth keys")
    ids = mols.truth_taut.astype(str).to_numpy()
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    by = F.load_json(directory / "gl_e1_by_adduct.json")
    saved = F.load_json(directory / "gl_e1.json")
    if not isinstance(by, dict) or not isinstance(saved, dict):
        raise ValueError("Missing E1 score caches")
    recon = F.by_adduct_mean(by, counts, lambda _: True)
    check = parity(saved, recon)
    models = dict(e1=saved, equal={m: equal_mean(per) for m, per in by.items()}, norm={})
    for mid, g in cands[cands.rank_fz < 25].sort_values(["mid", "rank_fz"]).groupby("mid"):
        models["norm"][mid] = normalized_mean(by.get(mid, {}), g.smiles.tolist(), g.formula.tolist())
    lists = F.build_lists(cands, mols, models, "fz", "is_truth_taut", 25)
    rr = {name: F.evaluate(lists, {name: 1.0}, "within", 25) for name in models}
    result = dict(panel=directory.name, reconstruction=check, n=len(mols), unique_identities=len(set(ids)),
                  truth_present=int(sum(bool(x["n"]) and bool(x["truth"].any()) for x in lists)))
    for name in ("equal", "norm"):
        stat = compare(rr["e1"], rr[name], ids)
        stat["polarity"] = {}
        for pol in sorted(mols.polarity.unique()):
            mask = (mols.polarity == pol).to_numpy()
            stat["polarity"][pol] = compare(rr["e1"][mask], rr[name][mask], ids[mask])
        stat["polarity_guard"] = all(v["delta"] >= -0.005 for v in stat["polarity"].values() if v["n"] >= 30)
        result[name] = stat
    result["primary_pass"] = bool(check["passed"] and result["equal"]["ci"][0] > 0 and result["equal"]["polarity_guard"])
    result["input_sha256"] = {f: digest(directory / f) for f in
                              ("mols.parquet", "cands.parquet", "gl_e1.json", "gl_e1_by_adduct.json")}
    return result, set(ids)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=ROOT / "reports/codex_research_2026-10-16/adduct_study.json")
    args = ap.parse_args()
    results, identities = [], []
    for name in HALVES:
        result, ids = run_half(ROOT / "reports/val" / name)
        results.append(result)
        identities.append(ids)
    overlap = len(identities[0] & identities[1])
    advance = bool(not overlap and all(r["primary_pass"] for r in results))
    out = dict(experiment="expA78_codex_adduct", primary="equal", secondary_diagnostic_only="norm", halves=results,
               cross_half_identity_overlap=overlap, candidate_study_pass=advance,
               decision="REQUIRES_FINAL_PANEL_REPLAY" if advance else "STOP_AGGREGATION_PROPOSAL",
               code_sha256=digest(__file__), evaluator_sha256=digest(F.__file__),
               prereg_sha256=digest(ROOT / "reports/codex_research_2026-10-16/adduct_preregister.md"),
               scope="Cached HOLD-180 candidate lists only; no final-pipeline or public-score claim")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
