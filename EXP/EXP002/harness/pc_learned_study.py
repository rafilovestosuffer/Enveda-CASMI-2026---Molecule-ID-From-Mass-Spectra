"""Learned within-PubChem-list ranker vs the child-020 hand-set cross-formula z-sum (offline, CPU).

    python EXP/EXP002/harness/pc_learned_study.py [--B 2000] [--seeds 0 1 2] [--out reports/val/pc_learned_study.json]

Decision rule (fixed BEFORE any result was seen):
  PASS iff (1) pooled HOLD-180 depth-25 sets (fwd-hold + fwd-hold-h180): OOF MRR gain of the learned ranker (all
  features) over (b) = z(fz)+z(ICE)+z(GL)+z(E1), weights 1, has a paired-bootstrap 95% CI entirely above 0 and
  mean >= +0.01; AND (2) on NPX dbdrop (PubChem list, 250 NPs) the popularity-free model's MRR is not worse than (b)
  by more than 0.005.
Ranks WITHIN the PubChem list only (no gate, no promotion above main-list rank 1). MRR@25 over ALL molecules (truth
absent -> 0), dedup by tautomer metric key (fwd_hold_eval.rr_of). Folds = random assignment of ik14 (structure) groups.
Aggregates only; no spectra / SMILES / labels are printed or written.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT))
from fwd_hold_eval import ci, load_models, rr_of, zs  # noqa: E402

TOPK = 25
SETS = {"hold": ("enveda-exp002-fwd-hold", 25), "h180": ("enveda-exp002-fwd-hold-h180", 25),
        "d100": ("enveda-exp002-fwd-hold-d100", 100)}
POP = ["lsid", "lpmid", "lpatent", "npbits", "has_cid"]
GRID = [0.0, 0.25, 0.5, 1.0, 2.0]
MODELS = ("ice", "gl", "e1")
PARAMS = dict(objective="lambdarank", learning_rate=0.05, num_leaves=15, min_data_in_leaf=20, feature_fraction=0.8,
              bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0, lambdarank_truncation_level=25, verbose=-1,
              num_threads=4)
NROUND = 200


# ------------------------------------------------------------------------------------------------ features -------
def rank_desc(v: np.ndarray) -> np.ndarray:
    """0-based rank of each element by descending value (NaN last)."""
    key = np.where(np.isfinite(v), -v, np.inf)
    o = np.argsort(key, kind="stable")
    r = np.empty(len(v)); r[o] = np.arange(len(v))
    return r


def make_features(fz, forms, fw: dict, pop: dict | None, polarity: float | None):
    """Per-candidate feature matrix for ONE molecule's candidate list (list order = descending fz).
    fz: (n,), forms: list[str], fw: {model: (n,) raw scores, NaN missing}, pop: {name: (n,)} or None."""
    n = len(fz)
    cols, names = [], []

    def add(name, v):
        names.append(name); cols.append(np.asarray(v, np.float64))
    fzz = zs(fz)
    add("fz", fz); add("fz_z", fzz); add("fz_rank", rank_desc(fz)); add("fz_delta_top", fz - np.nanmax(fz))
    add("list_n", np.full(n, n))
    hand = fzz.copy()
    for k in MODELS:
        v = fw[k]
        ok = np.isfinite(v)
        z = zs(v)
        hand = hand + z
        add(f"{k}_raw", v); add(f"{k}_z", np.where(ok, z, 0.0)); add(f"{k}_rank", np.where(ok, rank_desc(v), np.nan))
        add(f"{k}_miss", (~ok).astype(float)); add(f"{k}_delta_top", np.where(ok, v - np.nanmax(v), np.nan) if ok.any() else np.full(n, np.nan))
    add("hand_z", hand); add("hand_rank", rank_desc(hand))
    fidx: dict = {}
    for i, f in enumerate(forms):
        fidx.setdefault(f, []).append(i)
    gsize = np.zeros(n); gbest = np.zeros(n); grank = np.zeros(n); wrank = np.zeros(n); gforw = np.zeros(n)
    best = {f: fz[ix].max() for f, ix in fidx.items()}
    order = sorted(best, key=lambda f: -best[f])
    for f, ix in fidx.items():
        gsize[ix] = len(ix); grank[ix] = order.index(f); gbest[ix] = best[f] - np.nanmax(fz)
        wrank[ix] = rank_desc(fz[ix])
    add("form_size", gsize); add("form_rank", grank); add("form_best_delta", gbest); add("form_within_rank", wrank)
    if pop is not None:
        for k in POP:
            add(k, pop[k])
        add("pol", np.full(n, polarity))
    return np.column_stack(cols), names


def build_set(tag: str, rd: Path | None = None) -> list[dict]:
    d = rd or ROOT / "reports" / "val" / SETS[tag][0]
    depth = SETS[tag][1]
    mols = pd.read_parquet(d / "mols.parquet")
    C = pd.read_parquet(d / "cands.parquet")
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = load_models(d, counts)
    pol = {"pos": 1.0, "neg": -1.0, "mixed": 0.0}
    grp = {m: g for m, g in C[C.rank_fz < depth].sort_values(["mid", "rank_fz"]).groupby("mid", sort=False)}
    out = []
    for m, ik, p in zip(mols.mid, mols.ik14, mols.polarity):
        g = grp.get(m)
        if g is None or not len(g):
            continue
        smis = g.smiles.tolist()
        fw = {}
        for k in MODELS:
            dm = (models.get(k) or {}).get(m) or {}
            fw[k] = np.array([float(dm[s]) if dm.get(s) is not None else np.nan for s in smis])
        fz = g.fz.to_numpy(np.float64)
        X, names = make_features(fz, g.formula.tolist(), fw, {k: g[k].to_numpy(np.float64) for k in POP}, pol[p])
        out.append(dict(set=tag, mid=f"{tag}:{m}", ik14=ik, n=len(g), X=X, names=names, y=g.is_truth_taut.to_numpy(bool),
                        keys=g.taut_key.where(g.taut_key.notna(), None).tolist(), fz=fz,
                        fw=fw, forms=g.formula.tolist()))
    return out


# ------------------------------------------------------------------------------------------------ baselines -----
def hand_scores(L: dict, w: dict) -> np.ndarray:
    s = zs(L["fz"])
    for k, x in w.items():
        if x:
            s = s + x * zs(L["fw"][k])
    return s


def rr_scores(L: dict, score: np.ndarray) -> float:
    return rr_of(np.argsort(-score, kind="stable"), L["y"], L["keys"], TOPK)


def grid_matrix(lists):
    combos = [c for c in itertools.product(GRID, repeat=3) if any(c)]
    R = np.zeros((len(lists), len(combos)))
    for j, L in enumerate(lists):
        for i, c in enumerate(combos):
            R[j, i] = rr_scores(L, hand_scores(L, dict(zip(MODELS, c))))
    return combos, R


# ------------------------------------------------------------------------------------------------ training ------
def fit_lgb(lists, cols, seed, nround=NROUND):
    import lightgbm as lgb
    tr = [L for L in lists if L["y"].any()]
    X = np.vstack([L["X"][:, cols] for L in tr]); y = np.concatenate([L["y"] for L in tr]).astype(int)
    ds = lgb.Dataset(X, y, group=[L["n"] for L in tr], free_raw_data=False)
    return lgb.train(dict(PARAMS, seed=seed, bagging_seed=seed, feature_fraction_seed=seed), ds, nround)


def folds_for(lists, seed, k=5):
    iks = sorted({L["ik14"] for L in lists})
    rng = np.random.default_rng(1000 + seed)
    perm = rng.permutation(len(iks))
    fold = {iks[i]: j % k for j, i in enumerate(perm)}
    return np.array([fold[L["ik14"]] for L in lists])


def oof(lists, cols, seed):
    f = folds_for(lists, seed)
    rr = np.zeros(len(lists))
    for k in range(5):
        te = np.where(f == k)[0]
        trn = [lists[i] for i in np.where(f != k)[0]]
        b = fit_lgb(trn, cols, seed)
        for i in te:
            rr[i] = rr_scores(lists[i], b.predict(lists[i]["X"][:, cols]))
    return rr, f


def summarize(r, base, B):
    d = r - base
    lo, hi = ci(d, B)
    return dict(n=len(r), mrr=round(float(r.mean()), 4), top1=round(float((r == 1).mean()), 4),
                d_vs_b=round(float(d.mean()), 4), ci=[round(lo, 4), round(hi, 4)])


# ------------------------------------------------------------------------------------------------ NPX ------------
def _forms(smis):
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog("rdApp.*")
    out = []
    for x in smis:
        try:
            out.append(CalcMolFormula(Chem.MolFromSmiles(x)))
        except Exception:
            out.append("?")
    return out


def load_npx(dirp: Path):
    n = dirp
    pc = json.loads((n / "pc.json").read_text())
    ice, gl, e1 = (json.loads((n / f"{k}.json").read_text()) for k in ("ice", "gl", "e1"))
    lab = pd.read_csv(n / "val_labels.csv")
    tk = json.loads((n.parent / "tautomer_keys.json").read_text()) if (n.parent / "tautomer_keys.json").exists() else {}
    from scripts.npx_harness import _taut_key  # noqa
    lists = []
    for m, s in zip(lab.molecule_id, lab.smiles):
        p = pc.get(m)
        if not p or not p.get("pc"):
            lists.append(None); continue
        k = tk.get(s) or _taut_key(s)
        smis, keys = p["pc"], p["pc_keys"]
        fz = np.array(p["pc_fz"], float)
        fw = {}
        for name, dd in (("ice", ice), ("gl", gl), ("e1", e1)):
            dm = dd.get(m) or {}
            fw[name] = np.array([float(dm[x]) if dm.get(x) is not None else np.nan for x in smis])
        X, names = make_features(fz, p.get("pc_form") or _forms(smis), fw, None, None)
        lists.append(dict(n=len(smis), X=X, names=names, y=np.array([kk == k for kk in keys]), keys=keys, fz=fz, fw=fw))
    return lists


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=2000)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--out", default=str(ROOT / "reports/val/pc_learned_study.json"))
    ap.add_argument("--npx", default=str(ROOT / "reports/val/enveda-exp002-npx-dbdrop-full/npx/stage_cache"))
    ap.add_argument("--save-model", default=None)
    a = ap.parse_args()
    lists = []
    for t in SETS:
        lists += build_set(t)
    names = lists[0]["names"]
    allc = list(range(len(names)))
    nopop = [i for i, n in enumerate(names) if n not in POP + ["pol"]]
    sets = np.array([L["set"] for L in lists])
    print("molecules per set", {t: int((sets == t).sum()) for t in SETS}, "| features", len(names))
    ik_h = {L["ik14"] for L in lists if L["set"] == "hold"}; ik_g = {L["ik14"] for L in lists if L["set"] == "h180"}
    ik_d = {L["ik14"] for L in lists if L["set"] == "d100"}
    print("ik14 overlap hold&h180", len(ik_h & ik_g), "| hold&d100", len(ik_h & ik_d), "| h180&d100 (same molecules, "
          "deeper list; same fold)", len(ik_g & ik_d))
    R_fz = np.array([rr_scores(L, zs(L["fz"]) * 0 + L["fz"]) for L in lists])
    R_b = np.array([rr_scores(L, hand_scores(L, {k: 1.0 for k in MODELS})) for L in lists])
    combos, GM = grid_matrix(lists)
    res = dict(rule="PASS iff pooled HOLD-180 d25 gain vs (b) CI>0 and >=+0.01 AND NPX nopop not worse than (b) by "
                    ">0.005", n=dict(zip(SETS, [int((sets == t).sum()) for t in SETS])), seeds=a.seeds)
    views = {"hold": sets == "hold", "h180": sets == "h180", "pooled_d25": np.isin(sets, ["hold", "h180"]),
             "d100": sets == "d100"}
    rr = {"a_fz": R_fz, "b_handsum": R_b}
    seed_rows = {"all": [], "nopop": [], "c_grid": []}
    for s in a.seeds:
        r_all, f = oof(lists, allc, s)
        r_np, _ = oof(lists, nopop, s)
        r_c = np.zeros(len(lists))
        for k in range(5):
            tr, te = f != k, f == k
            best = int(np.argmax(GM[tr].mean(0)))
            r_c[te] = GM[te, best]
        seed_rows["all"].append(r_all); seed_rows["nopop"].append(r_np); seed_rows["c_grid"].append(r_c)
        print(f"seed {s}: pooled d25 MRR learned {r_all[views['pooled_d25']].mean():.4f} nopop "
              f"{r_np[views['pooled_d25']].mean():.4f} grid {r_c[views['pooled_d25']].mean():.4f} | (b) "
              f"{R_b[views['pooled_d25']].mean():.4f} fz {R_fz[views['pooled_d25']].mean():.4f}")
    rr["learned_all"] = np.mean(seed_rows["all"], 0); rr["learned_nopop"] = np.mean(seed_rows["nopop"], 0)
    rr["c_grid_trainfold"] = np.mean(seed_rows["c_grid"], 0)
    res["per_seed_pooled_d25"] = {k: [round(float(r[views["pooled_d25"]].mean()), 4) for r in v]
                                  for k, v in seed_rows.items()}
    res["per_seed_d100"] = {k: [round(float(r[views["d100"]].mean()), 4) for r in v] for k, v in seed_rows.items()}
    res["oof"] = {}
    for vname, msk in views.items():
        res["oof"][vname] = {}
        for k, r in rr.items():
            res["oof"][vname][k] = dict(mrr=round(float(r[msk].mean()), 4), top1=round(float((r[msk] == 1).mean()), 4))
        for k in ("learned_all", "learned_nopop", "c_grid_trainfold", "a_fz"):
            res["oof"][vname][k].update(summarize(rr[k][msk], R_b[msk], a.B))
        res["oof"][vname]["learned_all_vs_c_grid"] = summarize(rr["learned_all"][msk], rr["c_grid_trainfold"][msk], a.B)
        print(vname, json.dumps(res["oof"][vname]))
    res["grid_best_full"] = dict(zip(MODELS, combos[int(np.argmax(GM[views["pooled_d25"]].mean(0)))]))
    # truth in list ceiling
    res["truth_in_list"] = {v: int(sum(L["y"].any() for L, m in zip(lists, msk) if m)) for v, msk in views.items()}

    # ---- final model on all HOLD-180 data -> NPX
    npx = load_npx(Path(a.npx))
    ok = [L for L in npx if L is not None]
    r_b = np.array([rr_scores(L, hand_scores(L, {k: 1.0 for k in MODELS})) for L in ok])
    r_fz = np.array([rr_scores(L, L["fz"]) for L in ok])
    models_np = [fit_lgb(lists, nopop, s) for s in a.seeds]
    r_n = np.mean([[rr_scores(L, m.predict(L["X"][:, nopop])) for L in ok] for m in models_np], 0)
    res["npx"] = dict(n_mols=len(npx), n_with_list=len(ok), truth_in_list=int(sum(L["y"].any() for L in ok)),
                      popularity_features="not present in the NPX stage cache (no lsid/lpmid/lpatent/npbits/has_cid/"
                                          "polarity); the NPX model is the popularity-free model",
                      a_fz=dict(mrr=round(float(r_fz.mean()), 4)), b_handsum=dict(mrr=round(float(r_b.mean()), 4),
                                                                                  top1=round(float((r_b == 1).mean()), 4)),
                      learned_nopop=summarize(r_n, r_b, a.B))
    res["npx"]["learned_nopop_per_seed_mrr"] = [round(float(np.mean([rr_scores(L, m.predict(L["X"][:, nopop]))
                                                                      for L in ok])), 4) for m in models_np]
    print("NPX", json.dumps(res["npx"]))
    p = res["oof"]["pooled_d25"]["learned_all"]
    c1 = p["ci"][0] > 0 and p["d_vs_b"] >= 0.01
    c2 = res["npx"]["learned_nopop"]["d_vs_b"] >= -0.005
    res["decision"] = dict(clause1_pooled_hold180=bool(c1), clause2_npx_nopop=bool(c2), PASS=bool(c1 and c2))
    print("DECISION", res["decision"])
    Path(a.out).write_text(json.dumps(res, indent=1, default=str))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
