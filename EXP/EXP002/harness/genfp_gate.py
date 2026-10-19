"""expA89 gate: does adding fingerprint parents (F, G) beat generator config B? Counts only, no SMILES printed.

PRE-REGISTERED 16 Oct 2026 ~17:45 UTC, after expA84 passed with choice B and BEFORE any expA89 (F/G) number existed.
Inputs: reports/val/enveda-exp002-genfpgen-{dbdrop,lib,nospec}/genrecall.json + kernel log, and the expA84 results in
reports/val/enveda-exp002-genrecall-{mask}/genrecall.json.

X in {F_B_fp6, G_B_fp12} replaces B as the generator config of the full-pipeline GPU NPX test iff ALL hold:
  (1) determinism: this kernel's B equals expA84's B on every mask (truth_base, truth_gen, truth_gen_top1, gen_top1,
      gen_top1_wrong); otherwise nothing is read and B stays.
  (2) gain (dbdrop): truth_gen_top1(X) - truth_gen_top1(B) >= +3.
  (3) cost (lib and nospec): gen_top1_wrong(X) - gen_top1_wrong(B) <= +1 and truth_base(X) >= truth_base(B) - 1.
  (4) time: dbdrop base-cell seconds(X) <= 3 x seconds(A) (A from this kernel's log).
Both pass -> the larger truth_gen_top1 gain; tie -> F (fewer extra parents). No pass -> B stays (expA84 choice).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import genrecall_gate as G  # noqa: E402

ROOT = HERE.parents[2]
VAL = ROOT / "reports/val"
KEYS = ("truth_base", "truth_gen", "truth_gen_top1", "gen_top1", "gen_top1_wrong")


def main():
    new, old = {}, {}
    for m in ("dbdrop", "lib", "nospec"):
        new[m] = {r["cfg"]: r for r in json.loads((VAL / f"enveda-exp002-genfpgen-{m}/genrecall.json").read_text())["results"]}
        old[m] = {r["cfg"]: r for r in json.loads((VAL / f"enveda-exp002-genrecall-{m}/genrecall.json").read_text())["results"]}
    det = {m: all(new[m]["B_parents12"][k] == old[m]["B_parents12"][k] for k in KEYS) for m in new}
    sec_a = G.log_seconds_A(VAL / "enveda-exp002-genfpgen-dbdrop")
    verdict = {}
    for x in ("F_B_fp6", "G_B_fp12"):
        if any(x not in new[m] for m in new):
            verdict[x] = dict(missing=True, pass_=False)
            continue
        X = {m: new[m][x] for m in new}
        B = {m: new[m]["B_parents12"] for m in new}
        g_top = X["dbdrop"]["truth_gen_top1"] - B["dbdrop"]["truth_gen_top1"]
        cost = {m: dict(gen_top1_wrong=X[m]["gen_top1_wrong"] - B[m]["gen_top1_wrong"],
                        truth_base=X[m]["truth_base"] - B[m]["truth_base"]) for m in ("lib", "nospec")}
        ratio = None if not sec_a else round(X["dbdrop"]["seconds"] / sec_a, 2)
        ok = dict(gain=g_top >= 3, cost_ok=all(c["gen_top1_wrong"] <= 1 and c["truth_base"] >= -1 for c in cost.values()),
                  time_ok=ratio is not None and ratio <= 3.0)
        verdict[x] = dict(dbdrop_truth_gen=X["dbdrop"]["truth_gen"] - B["dbdrop"]["truth_gen"], dbdrop_truth_gen_top1=g_top,
                          cost=cost, time_ratio=ratio, fp_stats={m: X[m].get("fp_stats") for m in X}, **ok,
                          pass_=bool(all(det.values()) and all(ok.values())))
    passing = [x for x in ("F_B_fp6", "G_B_fp12") if verdict[x]["pass_"]]
    choice = max(passing, key=lambda x: (verdict[x]["dbdrop_truth_gen_top1"], x == "F_B_fp6")) if passing else "B_parents12"
    out = dict(rule="expA89 pre-registered 16 Oct 2026 (see docstring)", determinism=det, seconds_A_dbdrop=sec_a,
               B={m: {k: new[m]["B_parents12"][k] for k in KEYS} for m in new}, verdict=verdict, choice=choice)
    (VAL / "genfp_gate.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
