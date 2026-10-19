"""expA84 gate: does a bigger engine-1 generator config earn a full-pipeline GPU test? Counts only, no SMILES printed.

PRE-REGISTERED 16 Oct 2026 ~14:10 UTC (clause 1 amended 14:20 UTC), before any genrecall result was downloaded or read.
Inputs: reports/val/enveda-exp002-genrecall-{dbdrop,lib,nospec}/ (genrecall.json, genrecall_base_A_production.json, the
kernel .log), and the earlier full NPX stage caches (lib, dbdrop full; nospec has only the 10-molecule smoke).

Config X in {B_parents12, C_parents12_cap} earns a full-pipeline GPU NPX run (forward-model scores for its new
candidates, then the child-028/029 stack replay incl. the class-3 simulation) iff ALL hold:
  (1) comparable: config A's base lists reproduce the earlier GPU stage caches on lib and dbdrop (full) and on the
      nospec smoke molecules: the truth's base rank (1..25 or absent) is identical for >= 97% of the shared molecules
      AND the mean top-25 score-key set overlap is >= 0.95; otherwise nothing is read.
      [Amended 16 Oct 2026 14:20 UTC, before any result: the first wording (identical top-25 order for >= 99%) is too
      strict for a CPU kernel vs the GPU stage caches, where float noise in FPNet can swap near-tied candidates. The
      A-vs-X comparison is inside one kernel and is unaffected.]
  (2) gain (dbdrop, truth purged): truth_gen(X) - truth_gen(A) >= +6 molecules, or
      truth_gen_top1(X) - truth_gen_top1(A) >= +3.
  (3) cost (lib and nospec, truth in the pool): gen_top1_wrong(X) - gen_top1_wrong(A) <= +2 molecules on each mask,
      and truth_base(X) >= truth_base(A) - 1 on each mask (pool truths do not leave the base list).
  (4) time: dbdrop base-cell seconds(X) <= 3 x seconds(A) (the hidden test is ~1.6x the panel; 9 h limit).
If both pass: the larger dbdrop truth_gen_top1 gain; tie -> B (cheaper). A pass is generator evidence only: a child needs
the full-pipeline panel replay under the expA76 do-no-harm reading (class-1 >= -0.003, class-3 sim CI low > 0).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VAL = ROOT / "reports/val"
REF = {"lib": VAL / "enveda-exp002-npx-lib-full/npx/stage_cache/base.json",
       "dbdrop": VAL / "enveda-exp002-npx-dbdrop-full/npx/stage_cache/base.json",
       "nospec": VAL / "enveda-exp002-npx-nospec/npx/stage_cache/base.json"}
CANDS = ("B_parents12", "C_parents12_cap")


def log_seconds_A(d):
    """Seconds of config A's base-list cell from the kernel log: first 'GENRECALL' line minus first pool re-rank line."""
    logs = sorted(d.glob("*.log"))
    if not logs:
        return None
    t_start = t_end = None
    for e in json.loads(logs[0].read_text(encoding="utf-8")):
        s = e.get("data", "")
        if t_start is None and s.startswith("v19 pool popularity re-rank"):
            t_start = float(e["time"])
        if t_end is None and s.startswith("GENRECALL {"):
            t_end = float(e["time"])
    return None if t_start is None or t_end is None else round(t_end - t_start)


def comparable(mask, d):
    """Truth base rank identity and top-25 score-key overlap of config A vs the earlier stage cache (counts only)."""
    import pandas as pd
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import npx_validation as NV
    a = json.loads((d / "genrecall_base_A_production.json").read_text(encoding="utf-8"))
    ref = json.loads(REF[mask].read_text(encoding="utf-8"))
    lab = pd.read_csv(REF[mask].parent / "val_labels.csv", dtype={"molecule_id": str}).set_index("molecule_id")
    mk = json.loads((REF[mask].parent / "metric_key.json").read_text(encoding="utf-8"))
    def key(s):
        if s not in mk:
            mk[s] = NV.canonicalize_smiles_to_ik14(s)
        return mk[s]
    def rank(v, t):
        return next((i + 1 for i, s in enumerate(list(v[0])[:25]) if key(s) == t), None)
    shared = sorted(set(a) & set(ref) & set(lab.index))
    same_rank, ov = 0, []
    for m in shared:
        t = NV.canonicalize_smiles_to_ik14(lab.loc[m, "smiles"])
        same_rank += int(rank(a[m], t) == rank(ref[m], t))
        ka, kr = set(list(a[m][1])[:25]), set(list(ref[m][1])[:25])
        ov.append(len(ka & kr) / max(1, len(ka | kr)))
    n = len(shared)
    return dict(shared=n, same_truth_rank=same_rank, frac=round(same_rank / n, 4) if n else 0.0,
                mean_top25_overlap=round(sum(ov) / n, 4) if n else 0.0)


def main():
    res, comp = {}, {}
    for mask in ("dbdrop", "lib", "nospec"):
        d = VAL / f"enveda-exp002-genrecall-{mask}"
        g = json.loads((d / "genrecall.json").read_text(encoding="utf-8"))
        res[mask] = {r["cfg"]: r for r in g["results"]}
        comp[mask] = comparable(mask, d)
    sec_a = log_seconds_A(VAL / "enveda-exp002-genrecall-dbdrop")
    ok1 = all(c["shared"] > 0 and c["frac"] >= 0.97 and c["mean_top25_overlap"] >= 0.95 for c in comp.values())
    A = {m: res[m]["A_production"] for m in res}
    verdict = {}
    for x in CANDS:
        X = {m: res[m][x] for m in res}
        g_gen = X["dbdrop"]["truth_gen"] - A["dbdrop"]["truth_gen"]
        g_top = X["dbdrop"]["truth_gen_top1"] - A["dbdrop"]["truth_gen_top1"]
        cost = {m: dict(gen_top1_wrong=X[m]["gen_top1_wrong"] - A[m]["gen_top1_wrong"],
                        truth_base=X[m]["truth_base"] - A[m]["truth_base"]) for m in ("lib", "nospec")}
        ok2 = g_gen >= 6 or g_top >= 3
        ok3 = all(c["gen_top1_wrong"] <= 2 and c["truth_base"] >= -1 for c in cost.values())
        ratio = None if not sec_a else round(X["dbdrop"]["seconds"] / sec_a, 2)
        ok4 = ratio is not None and ratio <= 3.0
        verdict[x] = dict(dbdrop_truth_gen=g_gen, dbdrop_truth_gen_top1=g_top, cost=cost, time_ratio=ratio,
                          gain=ok2, cost_ok=ok3, time_ok=ok4, pass_=bool(ok1 and ok2 and ok3 and ok4))
    passing = [x for x in CANDS if verdict[x]["pass_"]]
    choice = (max(passing, key=lambda x: (verdict[x]["dbdrop_truth_gen_top1"], x == "B_parents12")) if passing else None)
    out = dict(rule="expA84 pre-registered 16 Oct 2026 (see docstring)", comparable=comp, comparable_ok=ok1,
               seconds_A_dbdrop=sec_a, A=A, verdict=verdict, choice=choice)
    (VAL / "genrecall_gate.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(dict(comparable=comp, seconds_A=sec_a, verdict=verdict, choice=choice), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
