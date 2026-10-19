"""Measure E1 retention through the actual notebook's two PubChem ordering passes.

HOLD-180 is an off-domain, unseen-structure diagnostic, not a final-pipeline score.
Select the production-popularity candidate window, but use raw f.z for reordering,
as the scoring notebook does. All source data stays local; output is aggregates.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd

import fwd_hold_eval as F
import production_replay as P


def replay_pc(pc, ice, gl, e1, variant, modules, cells=None):
    import copy
    cells = cells or P.source_cells()
    ns = dict(np=np, time=time, PC=copy.deepcopy(pc), BASE={m: [[], [], 0.0, [], []] for m in pc},
              ICE_SCORES=ice, GL_SCORES=gl, E1_SCORES=e1, e1_covered=P.e1_covered,
              C20_W_E1=0.0 if variant == "c015" else 1.0,
              BASE_ICE=False, ICE_PC=True, ICE_LAM=1.0, GL_LAM=1.0, TOPN=60,
              ice_stats=dict(molecules=0, changed_top25=0, changed_top1=0), gl_stats={}, T0=time.time(),
              ice_fuse=modules[0], gl_fuse=modules[1])
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(cells["helpers"], "pc_helpers", "exec"), ns)
        exec(compile(cells["cross"], "pc_cross", "exec"), ns)
        before = {m: list(p["pc"]) for m, p in ns["PC"].items()}
        within = cells["within"]
        if variant == "c021_singlepass":
            assert within.count(P.OLD_PC_IF) == 1
            within = within.replace(P.OLD_PC_IF, P.NEW_PC_IF)
        exec(compile(within, "pc_within", "exec"), ns)
    assert ns["C15_STATS"]["errors"] == 0
    after = {m: list(p["pc"]) for m, p in ns["PC"].items()}
    return before, after


def evaluate(directory, modules, cells):
    C = pd.read_parquet(directory / "cands.parquet")
    M = pd.read_parquet(directory / "mols.parquet")
    # gl_mh reproduces the production checkpoint's protonated-only score input.
    counts = {m: json.loads(s) for m, s in zip(M.mid, M.adduct_counts)}
    models = F.load_models(directory, counts)
    pc, truth, keys = {}, {}, {}
    for mid, group in C[C.rank_prod < 25].sort_values(["mid", "rank_prod"]).groupby("mid", sort=False):
        pc[mid] = dict(pc=group.smiles.tolist(), pc_keys=group.taut_key.tolist(),
                       pc_form=group.formula.tolist(), pc_fz=group.fz.tolist())
        truth[mid] = set(group.loc[group.is_truth_taut, "taut_key"])
        keys[mid] = dict(zip(group.smiles, group.taut_key))
    def scores(lists):
        values = []
        for mid in M.mid:
            seen, rr = set(), 0.0
            for s in lists.get(mid, []):
                k = keys[mid][s]
                if k in seen:
                    continue
                seen.add(k)
                if k in truth[mid]:
                    rr = 1.0 / len(seen)
                    break
            values.append(rr)
        return np.asarray(values)
    rr, diagnostics = {}, {}
    for variant in ("c015", "c020", "c021_singlepass"):
        before, after = replay_pc(pc, models["ice"], models["gl_mh"], models["e1"], variant, modules, cells)
        rr[variant] = scores(after)
        diagnostics[variant] = dict(mrr_before_second_pass=float(scores(before).mean()),
            mrr_after_second_pass=float(rr[variant].mean()),
            second_pass_top1_changes=sum(before[m][:1] != after[m][:1] for m in pc))
    return dict(n=len(M), candidates="rank_prod < 25; raw fz rerank", gl="gl_mh",
                c020_vs_c015=P.summary(rr["c020"], rr["c015"]),
                singlepass_vs_c020=P.summary(rr["c021_singlepass"], rr["c020"]),
                singlepass_vs_c015=P.summary(rr["c021_singlepass"], rr["c015"]), diagnostics=diagnostics)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=P.ROOT / "reports/val/pc_singlepass_gm.json")
    args = ap.parse_args()
    fwd = P.DEFAULTS["nospec"].parent / "fwd"
    modules = (P.load_module(fwd / "fuse.py", "hold_ice"), P.load_module(fwd / "gl_fuse.py", "hold_gl"))
    cells = P.source_cells()
    result = {}
    for suffix in ("fwd-hold", "fwd-hold-h180", "fwd-hold-d100"):
        directory = P.ROOT / "reports/val" / f"enveda-exp002-{suffix}"
        result[suffix] = evaluate(directory, modules, cells)
        print(suffix, json.dumps(result[suffix]), flush=True)
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
