"""expA96: class-aware rank-1 arbiter over the candidate heads, CPU replay on production-lineage panels. Aggregates only.

PRE-REGISTERED 17 Oct 2026 ~03:10 UTC, before the nospece2 panel existed (a 3-panel run before that is a code check /
preview only and decides nothing).

Heads per molecule (child-028 replay = e1all_lock stack): F final top-1, F2 final rank 2, P pre-fusion top-1, G engine
1's generated base top-1, C PubChem-list top-1, E engine-2 top-1. Each DISTINCT candidate among them is one row with
inference-time features only:
  head flags is_F, is_F2, is_P, is_G, is_C, is_E; ranks (capped 30) in the final list, the pre-fusion list, engine 1's
  base list, the PubChem list, the engine-2 list; within-molecule z of E1 / GLACIER / ICEBERG scores (0 + a missing flag
  when unscored); molecule level: lib_max, PubChem rel (clipped to [-500, 1500]), S, log1p(top_pop), promotion fired,
  engine-1 base score margin, engine-2 list length, a generated head exists.
Label: candidate == truth (official metric key). Model: sklearn LogisticRegression(C=1.0, max_iter=2000) on standardized
features; 5-fold GroupKFold by molecule (the same NPX molecule is in every panel, so it never sits in train and test at
once); out-of-fold probabilities only.
Policy: put the candidate with the highest out-of-fold probability at rank 1 if its probability exceeds F's by more
than DELTA (primary DELTA = 0.10, secondary 0.0); the rest keeps child-028's final order (metric-identity de-dup, 25).
Panels: npx-lib (class 1), nospece2 (class 2 in-pool), npx-dbdrop (class 2 PubChem-only), npx-class3 (class 3 sim).
fold0_np panels are excluded: their engine-1 base lists carry PC-join rows tagged as generated (expA92).
RULE: the primary arbiter is a candidate iff, versus child-029 (the fixed rank-2 rule on the same heads), npx-lib and
nospece2 deltas are >= -0.003 and npx-dbdrop and npx-class3 paired CI lows are > 0. Reported also: deltas vs child-028
and class-mix-weighted pooled deltas for three mixes (lib/in-pool/PubChem-only/class3 = 25/25/25/25, 50/20/20/10,
20/20/30/30). Training data is one population of 250 famous compounds: a pass is panel evidence, the probes and an
independent class-3 panel must agree before any child.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import c027_stack_study as S  # noqa: E402
import gen_study as GS  # noqa: E402
import gen_cfg_study as GC  # noqa: E402
from arbiter_data import zmap  # noqa: E402

PANELS = [("npx-lib", "enveda-exp002-npx-lib-full", False), ("nospece2", "enveda-exp002-npx-nospece2-ccby", False),
          ("npx-dbdrop", "enveda-exp002-npx-dbdrop-full", False), ("npx-class3", "enveda-exp002-npx-dbdrop-full", True)]
HEADS = ("F", "F2", "P", "G", "C", "E")
# expA98 (fixed 17 Oct 2026 ~06:00 UTC, before any config-D dump existed): `--tag genD` runs the SAME pre-registered rule
# on the four full-pipeline dumps built with engine-1 generator config D (child-031 lineage); output arbiter_study_genD.json.
PANELS_TAGGED = {"genD": [("npx-lib", "enveda-exp002-npx-lib-genD", False),
                          ("nospece2", "enveda-exp002-npx-nospece2-ccby-genD", False),
                          ("npx-dbdrop", "enveda-exp002-npx-dbdrop-genD", False),
                          ("npx-class3", "enveda-exp002-npx-dbdrop-genD", True)]}
MIXES = {"equal": (0.25, 0.25, 0.25, 0.25), "lib_heavy": (0.5, 0.2, 0.2, 0.1), "novel_heavy": (0.2, 0.2, 0.3, 0.3)}
DELTAS = (0.10, 0.0)
# expA99 (fixed 17 Oct 2026 ~06:10 UTC, after expA96 and the c028 gate FAIL, before any number of this variant): with
# env ARB_BASE_VARIANT=c027r the SAME features / model / folds / policy act on child-027's final list (no E1 rerank in
# the final list; the E1 scores stay features). The "c028" / "c029" columns then mean c027r / c027r + generated rank 2.
# RULE (same clauses, against the variant's own base): candidate iff vs c027r NPX lib and nospece2 >= -0.003 and NPX
# dbdrop and class-3 sim CI lows > 0. Output arbiter_study_c027r.json. Child-033 = c027 + E1 inference (scores only) +
# arbiter would follow only on a pass.
BASE_VARIANT = os.environ.get("ARB_BASE_VARIANT", "e1all_lock")


def cap(r):
    return float(min(r, 30)) if r is not None else 30.0


def panel_rows(name, panel, class3):
    data, fp = GS.load(panel, class3)
    key = data["key"]
    truth = {str(m): key(s) for m, s in data["lab"]["smiles"].items()}
    final, pre = run_c028(data, fp, name)
    final29, _ = run_c029(data, fp, name)
    gen = GS.gen_top(data)
    rows, lists = [], {}
    for m, t in truth.items():
        f = final.get(m, [])
        p = pre.get(m) or []
        eng = (data["eng"].get(m) or {}).get("smiles") or []
        b = data["base"].get(m) or [[], [], 0.0, [], []]
        pc = data["pc"].get(m) or {}
        pcl = list(pc.get("pc") or [])
        heads = dict(F=f[0] if f else None, F2=f[1] if len(f) > 1 else None, P=p[0] if p else None, G=gen.get(m),
                     C=pcl[0] if pcl else None, E=eng[0] if eng else None)
        lib_max = float(b[2]) if len(b) > 2 else 0.0
        rel = np.nan
        if pcl:
            fzt = pc.get("fz_top") if pc.get("fz_top") is not None else (pc.get("pc_fz") or [None])[0]
            bp = pc.get("best_pool_fz")
            rel = (float(fzt) - float(bp)) if fzt is not None and bp is not None and np.isfinite(bp) else 1500.0
        S_ = pc.get("S"); pop = float(pc.get("top_pop") or 0.0)
        promoted = bool(pcl) and lib_max < 0.9 and (((S_ is not None) and float(S_) > 6.0 and pop >= 5.0)
                                                    or (np.isfinite(rel) and rel > 150.0))
        scs = list(b[3]) if len(b) > 3 else []
        mol = dict(lib_max=lib_max, rel=float(np.clip(rel, -500, 1500)) if np.isfinite(rel) else 0.0,
                   rel_missing=float(not np.isfinite(rel)), S=float(S_) if S_ is not None else 0.0,
                   pop=float(np.log1p(pop)), promoted=float(promoted),
                   margin=float(scs[0] - scs[1]) if len(scs) > 1 else 0.0, n_eng=float(len(eng)),
                   has_gen=float(heads["G"] is not None))
        z = {n: zmap(data[n].get(m)) for n in ("e1", "gl", "ice")}
        lk = {key(s): i for i, s in reversed(list(enumerate(f[:30])))}
        cands = {}
        for h in HEADS:
            s = heads[h]
            if s is None:
                continue
            k = key(s)
            c = cands.setdefault(k, dict(smiles=s, flags=set()))
            c["flags"].add(h)
        for k, c in cands.items():
            s = c["smiles"]
            r = dict(panel=name, mid=m, ckey=k, y=float(k == t), **mol)
            for h in HEADS:
                r[f"is_{h}"] = float(h in c["flags"])
            r["rk_final"] = cap(lk.get(k, 29) + 1)
            r["rk_pre"] = cap(next((i for i, x in enumerate(p[:30], 1) if key(x) == k), None))
            r["rk_base"] = cap(next((i for i, x in enumerate(b[0][:30], 1) if key(x) == k), None))
            r["rk_pc"] = cap(next((i for i, x in enumerate(pcl[:30], 1) if key(x) == k), None))
            r["rk_eng"] = cap(next((i for i, x in enumerate(eng[:30], 1) if key(x) == k), None))
            for n in ("e1", "gl", "ice"):
                v = z[n].get(s)
                r[f"z_{n}"] = float(v) if v is not None and np.isfinite(v) else 0.0
                r[f"z_{n}_missing"] = float(v is None or not np.isfinite(v))
            rows.append(r)
        lists[m] = dict(final=f, final29=final29.get(m, []), truth=t, cand={k: c["smiles"] for k, c in cands.items()},
                        fkey=key(f[0]) if f else None)
    return pd.DataFrame(rows), lists, key


def run_c028(data, fp, name):
    final, pre = run_stack(data, fp, f"arb_{name}_{BASE_VARIANT}_base", None)
    return final, pre


def run_c029(data, fp, name):
    return run_stack(data, fp, f"arb_{name}_{BASE_VARIANT}_r2", "r2")


def run_stack(data, fp, tag, mode):
    import loss_anatomy as LA
    return LA.run_stack(data, fp, tag, mode, BASE_VARIANT)


FEATS = (["is_" + h for h in HEADS] + ["rk_final", "rk_pre", "rk_base", "rk_pc", "rk_eng", "z_e1", "z_gl", "z_ice",
         "z_e1_missing", "z_gl_missing", "z_ice_missing", "lib_max", "rel", "rel_missing", "S", "pop", "promoted",
         "margin", "n_eng", "has_gen"])


def oof_probs(df):
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    X = df[FEATS].to_numpy(dtype=float)
    y = df["y"].to_numpy(dtype=int)
    g = df["mid"].astype(str).to_numpy()
    p = np.zeros(len(df))
    for tr, te in GroupKFold(n_splits=5).split(X, y, g):
        mdl = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
        mdl.fit(X[tr], y[tr])
        p[te] = mdl.predict_proba(X[te])[:, 1]
    return p


def policy_rr(df, lists, key, delta):
    """Per panel: reciprocal ranks of child-028, child-029 and the arbiter (molecule order of the panel's lists)."""
    out = {}
    for name, sub in df.groupby("panel", sort=False):
        L = lists[name]
        best = sub.sort_values("prob", ascending=False).groupby("mid").head(1).set_index("mid")
        pf = sub[sub.is_F == 1].set_index("mid")["prob"]
        rr = {"c028": [], "c029": [], "arb": []}
        for m, v in L.items():
            t = v["truth"]
            def rr_of(lst):
                return next((1.0 / i for i, s in enumerate(lst[:25], 1) if key(s) == t), 0.0)
            rr["c028"].append(rr_of(v["final"]))
            rr["c029"].append(rr_of(v["final29"]))
            new = v["final"]
            if m in best.index and v["fkey"] is not None:
                b = best.loc[m]
                if b["ckey"] != v["fkey"] and b["prob"] - float(pf.get(m, 0.0)) > delta:
                    head = v["cand"][b["ckey"]]
                    new = ([head] + [s for s in v["final"] if key(s) != b["ckey"]])[:25]
            rr["arb"].append(rr_of(new))
        out[name] = {k: np.asarray(x) for k, x in rr.items()}
    return out


def main():
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else None
    panels = PANELS_TAGGED[tag] if tag else PANELS
    frames, lists, key = [], {}, None
    for name, panel, c3 in panels:
        if not (S.VAL / panel / "npx" / "stage_cache" / "base.json").exists():
            print("missing panel", name, panel)
            continue
        df, L, key = panel_rows(name, panel, c3)
        frames.append(df); lists[name] = L
    df = pd.concat(frames, ignore_index=True)
    df["prob"] = oof_probs(df)
    res = dict(rule="expA96 pre-registered 17 Oct 2026 (docstring)", panels=sorted(lists), rows=int(len(df)),
               complete=set(lists) == {p[0] for p in panels}, by_delta={}, tag=tag)
    for delta in DELTAS:
        rr = policy_rr(df, lists, key, delta)
        per = {}
        for name, v in rr.items():
            per[name] = {}
            for ref in ("c028", "c029"):
                d, lo, hi = PR.H.bootstrap_delta(v["arb"], v[ref])
                per[name][f"vs_{ref}"] = dict(delta=d, ci=[lo, hi], wins=int((v["arb"] > v[ref]).sum()),
                                              losses=int((v["arb"] < v[ref]).sum()))
            per[name]["mrr"] = {k: float(x.mean()) for k, x in v.items()}
        pooled = {}
        names = ["npx-lib", "nospece2", "npx-dbdrop", "npx-class3"]
        if all(n in per for n in names):
            for mix, w in MIXES.items():
                pooled[mix] = {ref: float(sum(wi * per[n][f"vs_{ref}"]["delta"] for wi, n in zip(w, names)))
                               for ref in ("c028", "c029")}
        ok = None
        if res["complete"]:
            ref = "vs_c029" if BASE_VARIANT == "e1all_lock" else "vs_c028"     # expA99: against its own base c027r
            ok = bool(per["npx-lib"][ref]["delta"] >= -0.003 and per["nospece2"][ref]["delta"] >= -0.003
                      and per["npx-dbdrop"][ref]["ci"][0] > 0 and per["npx-class3"][ref]["ci"][0] > 0)
        res["by_delta"][str(delta)] = dict(per_panel=per, pooled=pooled, candidate=ok)
    base = (f"arbiter_study_{tag}" if tag else "arbiter_study") + ("" if BASE_VARIANT == "e1all_lock" else f"_{BASE_VARIANT}")
    dest = Path(os.environ.get("OUT", S.VAL / (f"{base}.json" if res["complete"] else f"{base}_preview.json")))
    dest.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps({d: dict(candidate=v["candidate"], **{n: round(p["vs_c029"]["delta"], 4) for n, p in v["per_panel"].items()})
                      for d, v in res["by_delta"].items()}, indent=1))


if __name__ == "__main__":
    main()
