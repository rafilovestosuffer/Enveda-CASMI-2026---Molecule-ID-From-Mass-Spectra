"""expA95 gate: does adding 6 fingerprint parents to config D (H) beat D? Counts only, no SMILES printed.

PRE-REGISTERED 16 Oct 2026 ~19:50 UTC, before any H number existed (D's dbdrop and nospec numbers were known).
Inputs: reports/val/enveda-exp002-genfpgend-{dbdrop,lib,nospec}/genrecall.json + the dbdrop kernel log, and the expA86
D results in reports/val/enveda-exp002-genparents-{mask}/genrecall.json.

H earns a second-round full-pipeline GPU NPX test (instead of, or after, the config chosen by gen_select.py) iff:
  (1) reproducibility: this kernel's D is within +-1 molecule of expA86's D (truth_base, truth_gen, truth_gen_top1,
      gen_top1, gen_top1_wrong) on every mask where the expA86 result exists; otherwise nothing is read.
      [Amended 16 Oct 2026 21:53 UTC, BEFORE any H number: exact equality is not reproducible across Kaggle CPU
      machines. expA89 showed the untouched production config A differing by 1 molecule between two kernels (nospec
      truth_base 249 vs 250) and B by 1 (dbdrop truth_gen_top1 68 vs 67); the +3 gain threshold stays above that noise.
      The expA89 gate, which failed on its exact-equality clause, is NOT re-read under this tolerance.]
  (2) gain (dbdrop): truth_gen_top1(H) - truth_gen_top1(D) >= +3.
  (3) cost (lib and nospec): gen_top1_wrong(H) - gen_top1_wrong(D) <= +1 and truth_base(H) >= truth_base(D) - 1.
  (4) time: dbdrop base-cell seconds(H) <= 3 x seconds(A) (A from this kernel's log).
A pass is generator evidence only; the full-pipeline replay rule (expA90) decides any child.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import genrecall_gate as G  # noqa: E402

VAL = HERE.parents[2] / "reports/val"
KEYS = ("truth_base", "truth_gen", "truth_gen_top1", "gen_top1", "gen_top1_wrong")


def load(folder, m):
    p = VAL / f"enveda-exp002-{folder}-{m}/genrecall.json"
    return {r["cfg"]: r for r in json.loads(p.read_text())["results"]} if p.exists() else None


def main():
    new = {m: load("genfpgend", m) for m in ("dbdrop", "lib", "nospec")}
    old = {m: load("genparents", m) for m in ("dbdrop", "lib", "nospec")}
    if not all(new.values()):
        print(json.dumps(dict(missing=[m for m, v in new.items() if not v])))
        return 1
    det = {m: all(abs(new[m]["D_parents30"][k] - old[m]["D_parents30"][k]) <= 1 for k in KEYS) for m in new if old[m]}
    D = {m: new[m]["D_parents30"] for m in new}
    H = {m: new[m].get("H_D_fp6") for m in new}
    if not all(H.values()):
        out = dict(determinism=det, verdict=dict(missing=[m for m, v in H.items() if not v], pass_=False))
    else:
        sec_a = G.log_seconds_A(VAL / "enveda-exp002-genfpgend-dbdrop")
        g_top = H["dbdrop"]["truth_gen_top1"] - D["dbdrop"]["truth_gen_top1"]
        cost = {m: dict(gen_top1_wrong=H[m]["gen_top1_wrong"] - D[m]["gen_top1_wrong"],
                        truth_base=H[m]["truth_base"] - D[m]["truth_base"]) for m in ("lib", "nospec")}
        ratio = None if not sec_a else round(H["dbdrop"]["seconds"] / sec_a, 2)
        ok = dict(determinism=all(det.values()) and len(det) >= 1, gain=g_top >= 3,
                  cost_ok=all(c["gen_top1_wrong"] <= 1 and c["truth_base"] >= -1 for c in cost.values()),
                  time_ok=ratio is not None and ratio <= 3.0)
        out = dict(determinism=det, D={m: {k: D[m][k] for k in KEYS} for m in D},
                   verdict=dict(dbdrop_truth_gen=H["dbdrop"]["truth_gen"] - D["dbdrop"]["truth_gen"],
                                dbdrop_truth_gen_top1=g_top, cost=cost, time_ratio=ratio,
                                fp_stats={m: H[m].get("fp_stats") for m in H}, **ok, pass_=bool(all(ok.values()))))
    out["rule"] = "expA95 pre-registered 16 Oct 2026 (docstring)"
    (VAL / "genh_gate.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
