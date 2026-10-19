"""Which engine-1 generator config goes to the 17 Oct full-pipeline GPU NPX test? Counts only.

PRE-REGISTERED 16 Oct 2026 ~17:30 UTC. Disclosure: config D's NPX dbdrop numbers (expA86 kernel: generated truths 128,
at base rank 1 80, generated wrong top-1 11 = A) were seen before this rule was written; D's lib / nospec cost side
(kernels pushed 17:25 UTC) and every F / G number (expA89) were not.

Eligible configs:
  B, C  passed the expA84 gate (reports/val/genrecall_gate.json pass_).
  D     if, in the expA86 kernels (A and D in the same kernel per mask), on BOTH lib and nospec:
        gen_top1_wrong(D) - gen_top1_wrong(A) <= +2 and truth_base(D) >= truth_base(A) - 1, and on dbdrop
        seconds(D) <= 3 x seconds(A) (A from the log; it includes the analog dump, which biases the ratio low).
  F, G  if harness/genfp_gate.py passes them (reports/val/genfp_gate.json verdict pass_).
Choice: the eligible config with the largest NPX dbdrop truth_gen_top1; ties -> fewer extra parents (B, C, F, D, G).
GPU tag: the choice if the NPX builder supports it (all of B, C, D, F, G via --gencfg since gen_patch.py, 16 Oct ~18:10
UTC, still before any F/G number); otherwise the best eligible buildable config.
Missing inputs make a config ineligible; with nothing else eligible the GPU tag stays genB (the expA84 choice).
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
ORDER = ("B_parents12", "C_parents12_cap", "F_B_fp6", "D_parents30", "G_B_fp12")
TAG = {"B_parents12": "genB", "C_parents12_cap": "genC", "D_parents30": "genD", "F_B_fp6": "genF", "G_B_fp12": "genG"}
BUILDABLE = {"genB", "genC", "genD", "genF", "genG"}   # F/G via gen_patch.py since 16 Oct ~18:10 UTC


def res(folder, mask):
    p = VAL / f"enveda-exp002-{folder}-{mask}/genrecall.json"
    return {r["cfg"]: r for r in json.loads(p.read_text())["results"]} if p.exists() else None


def main():
    table, eligible, notes = {}, [], []
    gate = json.loads((VAL / "genrecall_gate.json").read_text()) if (VAL / "genrecall_gate.json").exists() else {}
    db = res("genrecall", "dbdrop") or {}
    for x in ("B_parents12", "C_parents12_cap"):
        if gate.get("verdict", {}).get(x, {}).get("pass_") and x in db:
            eligible.append(x); table[x] = db[x]["truth_gen_top1"]
    dd = {m: res("genparents", m) for m in ("dbdrop", "lib", "nospec")}
    if all(dd.values()) and all("D_parents30" in v for v in dd.values()):
        cost = {m: dict(gen_top1_wrong=dd[m]["D_parents30"]["gen_top1_wrong"] - dd[m]["A_production"]["gen_top1_wrong"],
                        truth_base=dd[m]["D_parents30"]["truth_base"] - dd[m]["A_production"]["truth_base"])
                for m in ("lib", "nospec")}
        sec_a = G.log_seconds_A(VAL / "enveda-exp002-genparents-dbdrop")
        ratio = None if not sec_a else dd["dbdrop"]["D_parents30"]["seconds"] / sec_a
        ok = all(c["gen_top1_wrong"] <= 2 and c["truth_base"] >= -1 for c in cost.values()) and ratio is not None and ratio <= 3
        notes.append(dict(D=dict(cost=cost, time_ratio=None if ratio is None else round(ratio, 2), eligible=bool(ok))))
        if ok:
            eligible.append("D_parents30"); table["D_parents30"] = dd["dbdrop"]["D_parents30"]["truth_gen_top1"]
    else:
        notes.append(dict(D="cost-side results missing: ineligible"))
    fg = json.loads((VAL / "genfp_gate.json").read_text()) if (VAL / "genfp_gate.json").exists() else None
    fpd = res("genfpgen", "dbdrop") or {}
    for x in ("F_B_fp6", "G_B_fp12"):
        if fg and fg.get("verdict", {}).get(x, {}).get("pass_") and x in fpd:
            eligible.append(x); table[x] = fpd[x]["truth_gen_top1"]
    if not fg:
        notes.append(dict(FG="genfp_gate.json missing: F/G ineligible"))
    rank = sorted(eligible, key=lambda x: (-table[x], ORDER.index(x)))
    choice = rank[0] if rank else "B_parents12"
    gpu = next((TAG[x] for x in rank if TAG[x] in BUILDABLE), "genB")
    out = dict(rule="pre-registered 16 Oct 2026 ~17:30 UTC (docstring)", eligible_truth_gen_top1=table, ranking=rank,
               choice=choice, gpu_tag=gpu, notes=notes,
               follow_up=None if TAG[choice] == gpu else f"{choice} needs NPX builder support (FPGEN patch); GPU runs use {gpu}")
    (VAL / "gen_select.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
