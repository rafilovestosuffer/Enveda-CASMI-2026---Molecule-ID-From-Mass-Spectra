"""expA74 decision: E1-big vs E1 on HOLD-180 PubChem candidates (output of kernel rhrhrhrhrh/enveda-exp002-e1big-eval).

    .venv/Scripts/python.exe EXP/EXP002/harness/e1big_compare.py --dir <downloaded e1big-eval output> [--train-log <e1big dir>]

The eval kernel scored the same rows (fwd_hold / fwd_hold_h180 candidate tables, re-derived query spectra) with E1 and with
E1-big; <dir>/<half>_e1 and <dir>/<half>_e1big hold fwd_hold-format outputs (gl_e1.json, gl_e1_by_adduct.json, cands,
mols). Lists and re-ranks are fwd_hold_eval.py's own functions (base = the top-25 PubChem candidates by f.z, metric-key
truth, rr 0 when absent).
PRE-REGISTERED RULE (16 Oct 2026, in glacier_ft/kernel_big/glacier_big.py before any run): E1-big replaces E1 only if,
on BOTH halves, the E1-only within-formula re-rank (fwd_hold_eval 'e1 1', mode within, base fz) has an E1-big - E1
paired bootstrap 95% CI lower bound > 0, AND the training kernel's clean-eval all-adduct delta >= -0.005
(eval.json clean_guard_pass). Cross-formula, base prod and the polarity splits are reported, never used for the rule.
Aggregates only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import fwd_hold_eval as F

HALVES = ("hold", "h180")


def half_rr(d: Path, base: str, mode: str):
    mols = pd.read_parquet(d / "mols.parquet").sort_values("sel_rank").reset_index(drop=True)
    C = pd.read_parquet(d / "cands.parquet")
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = F.load_models(d, counts)
    lists = F.build_lists(C, mols, models, base, "is_truth_taut")
    return F.evaluate(lists, {"e1": 1.0}, mode), F.evaluate(lists, {}, "cross"), mols


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", required=True)
    ap.add_argument("--train-log", default=None, help="downloaded rhrhrhrhrh/enveda-exp002-e1big output (eval.json)")
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    root = Path(a.dir)
    res = dict(halves={}, rule="both halves: within/fz e1-1 CI low > 0 and clean_guard_pass")
    ok = True
    for h in HALVES:
        out = {}
        for base in ("fz", "prod"):
            for mode in ("within", "cross"):
                r1, r0, mols = half_rr(root / f"{h}_e1", base, mode)
                r2, r0b, mols2 = half_rr(root / f"{h}_e1big", base, mode)
                assert list(mols.mid) == list(mols2.mid) and np.allclose(r0, r0b), "halves do not share rows"
                d = r2 - r1
                lo, hi = F.ci(d, a.B)
                pol = {p: round(float(d[(mols.polarity == p).to_numpy()].mean()), 4)
                       for p in ("pos", "neg", "mixed") if (mols.polarity == p).any()}
                out[f"{base}|{mode}"] = dict(n=len(d), base_mrr=float(r0.mean()), e1=float(r1.mean()),
                                             e1big=float(r2.mean()), delta=float(d.mean()), ci=[lo, hi],
                                             wins=int((d > 0).sum()), losses=int((d < 0).sum()), by_polarity=pol)
        res["halves"][h] = out
        ok = ok and out["fz|within"]["ci"][0] > 0
    guard = None
    if a.train_log:
        ev = json.loads((Path(a.train_log) / "eval.json").read_text())
        guard = bool(ev.get("clean_guard_pass"))
        res["clean_eval"] = dict(guard_pass=guard, delta=ev.get("delta_post_minus_pre", {}).get("all"))
    res["rule_pass"] = bool(ok and guard)
    dest = Path(a.out) if a.out else root / "e1big_compare.json"
    dest.write_text(json.dumps(res, indent=1))
    for h in HALVES:
        v = res["halves"][h]["fz|within"]
        print(h, f"within/fz E1 {v['e1']:.4f} E1-big {v['e1big']:.4f} d {v['delta']:+.4f} [{v['ci'][0]:+.4f}, {v['ci'][1]:+.4f}]"
              f" W/L {v['wins']}/{v['losses']}")
    print("clean guard", guard, "| RULE", "PASS" if res["rule_pass"] else "FAIL")


if __name__ == "__main__":
    main()
