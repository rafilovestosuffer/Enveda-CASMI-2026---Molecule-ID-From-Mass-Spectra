"""S1: learned PubChem-tier ranker for pool-absent answers, trained on pc_dump groups.

    python EXP/EXP002/pc_ranker/train_s1.py --groups DIR [--out EXP/EXP002/pc_ranker/s1] [--seeds 0 1 2]

DIR holds pc_groups_<shard>.parquet + pc_groups_<shard>_meta.parquet from the pc_dump kernels. One group = one
simulated dbdrop molecule (truth removed from the pool); rows = its kept PubChem candidates.

Baseline = the production PubChem-channel score z(f.z over the shortlist) + 0.25 * pop (probe_core2.probe_one_pop).
Model = LightGBM lambdarank on group features, 5-fold GroupKFold by molecule, repeated over seeds. The metric is
MRR@25 of the truth inside the PubChem list over ALL groups (truth absent from the kept rows counts as 0), so the
recall ceiling of the dump is part of the number. Paired bootstrap CI model - baseline on the same groups.
Writes out/report.json, out/oof.parquet (group-level reciprocal ranks), out/model_full_seed<k>.txt (refit on all).
No SMILES or labels are printed.
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
POP_LAM = 0.25
FEATS = ["fz", "fz_z", "fz_rank", "part_z", "lsid", "lpmid", "lpatent", "pop", "pop_rank", "np_coconut", "np_lotus",
         "np_npatlas", "has_cid", "rel_pool", "top_gap", "log_n_window", "log_n_short", "base_score", "base_rank",
         "heavy", "n_N", "n_O", "n_S", "n_P", "n_hal", "rings", "arom_rings", "frac_sp3"]


def load_groups(d: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(str(d / "pc_groups_*.parquet")))
                      if not p.endswith("_meta.parquet")], ignore_index=True)
    meta = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(str(d / "pc_groups_*_meta.parquet")))],
                     ignore_index=True).drop_duplicates("mid")
    return rows, meta


def chem_feats(smiles: pd.Series) -> pd.DataFrame:
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMolDescriptors as D
    RDLogger.DisableLog("rdApp.*")
    out = []
    for s in smiles:
        m = Chem.MolFromSmiles(s)
        if m is None:
            out.append([np.nan] * 9)
            continue
        cnt = {}
        for at in m.GetAtoms():
            cnt[at.GetSymbol()] = cnt.get(at.GetSymbol(), 0) + 1
        out.append([m.GetNumHeavyAtoms(), cnt.get("N", 0), cnt.get("O", 0), cnt.get("S", 0), cnt.get("P", 0),
                    sum(cnt.get(x, 0) for x in ("F", "Cl", "Br", "I")), D.CalcNumRings(m), D.CalcNumAromaticRings(m),
                    D.CalcFractionCSP3(m)])
    return pd.DataFrame(out, columns=["heavy", "n_N", "n_O", "n_S", "n_P", "n_hal", "rings", "arom_rings", "frac_sp3"],
                        index=smiles.index)


def build_features(rows: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    df = rows.merge(meta[["mid", "fz_mean", "fz_std", "best_pool_fz", "n_window", "n_short"]], on="mid", how="left")
    df["fz_z"] = (df.fz - df.fz_mean) / (df.fz_std + 1e-9)
    g = df.groupby("mid")
    df["part_z"] = (df.part - g.part.transform("mean")) / (g.part.transform("std").fillna(0) + 1e-9)
    df["pop"] = df.lsid + df.lpmid
    df["pop_rank"] = g["pop"].rank(ascending=False, method="first")
    df["np_coconut"] = (df.npbits & 1) > 0
    df["np_lotus"] = (df.npbits & 2) > 0
    df["np_npatlas"] = (df.npbits & 4) > 0
    df["has_cid"] = df.has_cid.astype(float)
    df["rel_pool"] = df.fz - df.best_pool_fz
    df["top_gap"] = df.fz - g.fz.transform("max")
    df["log_n_window"] = np.log1p(df.n_window)
    df["log_n_short"] = np.log1p(df.n_short)
    df["base_score"] = df.fz_z + POP_LAM * df["pop"]
    df["base_rank"] = df.groupby("mid").base_score.rank(ascending=False, method="first")
    df = pd.concat([df, chem_feats(df.smiles)], axis=1)
    for c in ("np_coconut", "np_lotus", "np_npatlas"):
        df[c] = df[c].astype(float)
    return df


def group_rr(df: pd.DataFrame, score: str, k: int = 25) -> pd.Series:
    """Reciprocal rank of the truth by `score` within each group (0 if absent or below k)."""
    r = df.groupby("mid")[score].rank(ascending=False, method="first")
    t = df[df.is_truth].assign(r=r[df.is_truth])
    best = t.groupby("mid").r.min()
    rr = (1.0 / best).where(best <= k, 0.0)
    return rr


def evaluate(df: pd.DataFrame, all_mids: list, score: str) -> np.ndarray:
    rr = group_rr(df, score)
    return np.asarray([float(rr.get(m, 0.0)) for m in all_mids])


def boot(a: np.ndarray, b: np.ndarray, n: int = 2000, seed: int = 0) -> list[float]:
    d = a - b
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    return [round(float(d.mean()), 4), round(float(np.quantile(bs, 0.025)), 4), round(float(np.quantile(bs, 0.975)), 4)]


def fit(train: pd.DataFrame, seed: int, rounds: int = 400):
    import lightgbm as lgb
    train = train.sort_values("mid", kind="stable")
    grp = train.groupby("mid", sort=False).size().to_numpy()
    params = dict(objective="lambdarank", metric="map", eval_at=[25], learning_rate=0.05, num_leaves=31,
                  min_data_in_leaf=20, feature_fraction=0.8, bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0,
                  seed=seed, verbose=-1, lambdarank_truncation_level=25)
    ds = lgb.Dataset(train[FEATS].astype(float), label=train.is_truth.astype(int), group=grp)
    return lgb.train(params, ds, num_boost_round=rounds)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--groups", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "EXP" / "EXP002" / "pc_ranker" / "s1")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--drop-feats", nargs="*", default=[],
                    help="features left out (e.g. the NP bits when queries were selected by NP flag)")
    a = ap.parse_args(argv)
    global FEATS
    FEATS = [f for f in FEATS if f not in set(a.drop_feats)]
    from sklearn.model_selection import GroupKFold
    rows, meta = load_groups(a.groups)
    df = build_features(rows, meta)
    mids = sorted(meta.mid)
    has_t = set(df.mid[df.is_truth])
    rep = dict(n_groups=len(mids), n_rows=int(len(df)), groups_truth_in_rows=len(has_t),
               truth_in_window=int(meta.truth_in_window.sum()), truth_in_short=int(meta.truth_in_short.sum()))
    base = evaluate(df, mids, "base_score")
    rep["baseline_mrr25"] = round(float(base.mean()), 4)
    oof = pd.DataFrame({"mid": mids, "base": base})
    seeds_out = {}
    for seed in a.seeds:
        df["s1"] = np.nan
        gkf = GroupKFold(n_splits=a.folds, shuffle=True, random_state=seed)
        for tr_idx, te_idx in gkf.split(df, groups=df.mid):
            tr = df.iloc[tr_idx]
            tr = tr[tr.mid.isin(has_t)]                      # lambdarank needs a positive per group
            model = fit(tr, seed)
            df.iloc[te_idx, df.columns.get_loc("s1")] = model.predict(df.iloc[te_idx][FEATS].astype(float))
        s = evaluate(df, mids, "s1")
        oof[f"s1_seed{seed}"] = s
        seeds_out[seed] = dict(mrr25=round(float(s.mean()), 4), delta_ci=boot(s, base, seed=seed),
                               top1=round(float((s == 1).mean()), 4))
    rep["seeds"] = seeds_out
    mean_s = oof[[c for c in oof if c.startswith("s1_")]].mean(axis=1).to_numpy()
    rep["s1_mean_over_seeds_mrr25"] = round(float(mean_s.mean()), 4)
    rep["delta_mean_ci"] = boot(mean_s, base)
    a.out.mkdir(parents=True, exist_ok=True)
    for seed in a.seeds:
        fit(df[df.mid.isin(has_t)], seed).save_model(str(a.out / f"model_full_seed{seed}.txt"))
    imp = fit(df[df.mid.isin(has_t)], a.seeds[0]).feature_importance("gain")
    rep["gain"] = {f: round(float(v), 1) for f, v in sorted(zip(FEATS, imp), key=lambda x: -x[1])}
    oof.to_parquet(a.out / "oof.parquet", index=False)
    (a.out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("n_groups", "groups_truth_in_rows", "baseline_mrr25",
                                          "s1_mean_over_seeds_mrr25", "delta_mean_ci")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
