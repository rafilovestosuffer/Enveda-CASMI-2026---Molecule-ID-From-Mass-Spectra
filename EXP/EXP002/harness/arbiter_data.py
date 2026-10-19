"""expA82 data layer: per-molecule head table for a class-aware rank-1 arbiter (CPU replay of child-028; no SMILES out).

For every molecule of a panel, after the child-028 replay (e1all_lock stack), collect the candidate heads
  F final top-1 | P pre-fusion top-1 | E engine-2 top-1 | G engine 1's generated base top-1 | C PubChem-only top-1
their correctness, and inference-time features only (nothing derived from the truth):
  lib_max; PubChem rel = fz_top - best_pool_fz, S, top_pop, promotion fired (the merge rule); source of P
  (pool / gen / pc); agreement bits between heads; ranks of each head in the other lists (pre-fusion, engine 2, final);
  engine-1 base score margin; E1 / GLACIER / ICEBERG within-molecule z of F, P, E (NaN when unscored); spectra count
  and polarity mix. The mask (lib / nospece2 / dbdrop / class3) is the class label for a class-posterior model.
Output: a parquet under tmp/arbiter/ (git-ignored), one row per (panel, molecule index). Identifiers are dropped.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402
import gen_study as G  # noqa: E402

OUT = ROOT / "tmp/arbiter"
CLASS = {"npx-lib": "lib", "f0-lib": "lib", "npx-dbdrop": "dbdrop", "npx-class3": "class3", "nospece2": "nospece2",
         "f0-nospec": "nospec_blind"}


def zmap(d):
    """{smiles: z} over a molecule's finite scores."""
    if not isinstance(d, dict):
        return {}
    v = {k: float(x) for k, x in d.items() if isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x)}
    if len(v) < 2:
        return {}
    a = np.asarray(list(v.values()))
    sd = a.std(ddof=1)
    return {k: (x - a.mean()) / sd for k, x in v.items()} if sd > 0 else {}


def rank_in(lst, k, key):
    for i, s in enumerate(lst or [], 1):
        if key(s) == k:
            return i
    return 99


def run(tag, panel, class3):
    data, frag_path = G.load(panel, class3)
    key = data["key"]
    truth = {m: key(s) for m, s in data["lab"]["smiles"].items()}
    cells = S.cells_for(S.VARIANTS["e1all_lock"])
    cov, tags = S.CACHE / f"cov_ad_{tag}.json", S.CACHE / f"e2r2_ad_{tag}.json"
    cells["overlay"] = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
                        f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n") + cells["overlay"]
    seen = {}

    def obs(stage, ns):
        if stage == "legacy_fusion":
            seen["pre"] = {k: list(v) for k, v in ns["PREFUSION_LISTS"].items()}
    sub, final_pc, _ = PR.replay(data, "c009", cells, observer=obs)
    final = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
    gen = G.gen_top(data)
    rows = []
    for i, (m, t) in enumerate(truth.items()):
        f = final.get(m, [])
        pre = seen["pre"].get(m) or []
        eng = (data["eng"].get(m) or {}).get("smiles") or []
        b = data["base"].get(m) or [[], [], 0.0, [], []]
        pc = data["pc"].get(m) or {}
        pcl = final_pc.get(m) or list(pc.get("pc") or [])
        heads = dict(F=f[0] if f else None, P=pre[0] if pre else None, E=eng[0] if eng else None, G=gen.get(m),
                     C=pcl[0] if pcl else None)
        hk = {h: (key(s) if s else None) for h, s in heads.items()}
        lib_max = float(b[2]) if len(b) > 2 else 0.0
        rel = None
        if pc.get("pc"):
            fzt = pc.get("fz_top") if pc.get("fz_top") is not None else (pc.get("pc_fz") or [None])[0]
            bp = pc.get("best_pool_fz")
            rel = float(fzt) - float(bp) if fzt is not None and bp is not None and np.isfinite(bp) else 1e9
        S_ = pc.get("S"); pop = float(pc.get("top_pop") or 0.0)
        promoted = bool(pc.get("pc")) and lib_max < 0.9 and (((S_ is not None) and float(S_) > 6.0 and pop >= 5.0)
                                                             or (rel is not None and rel > 150.0))
        src = "none" if not heads["P"] else ("gen" if heads["G"] == heads["P"] else
                                              ("pool" if heads["P"] in (b[0] or []) else "pc"))
        e1z, glz, icz = zmap(data["e1"].get(m)), zmap(data["gl"].get(m)), zmap(data["ice"].get(m))
        scs = list(b[3]) if len(b) > 3 else []
        r = dict(panel=tag, cls=CLASS.get(tag, tag), idx=i, lib_max=lib_max, rel=np.nan if rel is None else min(rel, 5000.0),
                 S=np.nan if S_ is None else float(S_), top_pop=pop, promoted=promoted, p_src=src,
                 base_margin=float(scs[0] - scs[1]) if len(scs) > 1 else np.nan,
                 n_eng=len(eng), n_pre=len(pre), has_gen=heads["G"] is not None, has_pc=bool(pcl))
        for a in "FPEGC":
            r[f"ok_{a}"] = bool(hk[a] is not None and hk[a] == t)
        for a, bb in (("F", "P"), ("F", "E"), ("P", "E"), ("G", "F"), ("C", "F")):
            r[f"eq_{a}{bb}"] = bool(hk[a] is not None and hk[a] == hk[bb])
        for a in "FPE":
            k = hk[a]
            r[f"rk_{a}_in_pre"] = rank_in(pre, k, key) if k else 99
            r[f"rk_{a}_in_eng"] = rank_in(eng, k, key) if k else 99
            r[f"rk_{a}_in_final"] = rank_in(f, k, key) if k else 99
            s = heads[a]
            r[f"e1z_{a}"] = e1z.get(s, np.nan) if s else np.nan
            r[f"glz_{a}"] = glz.get(s, np.nan) if s else np.nan
            r[f"icz_{a}"] = icz.get(s, np.nan) if s else np.nan
        r["rr_final"] = next((1.0 / j for j, s in enumerate(f[:25], 1) if key(s) == t), 0.0)
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    panels = list(G.PANELS)
    if (S.VAL / "enveda-exp002-npx-nospece2-ccby" / "npx" / "stage_cache").exists():
        panels.append(("nospece2", "enveda-exp002-npx-nospece2-ccby", False))
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.concat([run(*p) for p in panels], ignore_index=True)
    df.to_parquet(OUT / "heads.parquet", index=False)
    summ = df.groupby("cls")[[c for c in df.columns if c.startswith("ok_")] + ["rr_final"]].mean().round(3)
    print(summ.to_string())
    print("rows", len(df), "->", OUT / "heads.parquet")


if __name__ == "__main__":
    main()
