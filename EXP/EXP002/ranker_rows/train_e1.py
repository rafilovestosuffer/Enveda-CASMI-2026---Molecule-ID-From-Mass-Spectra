"""Train our fold-safe engine-1 ranker on the rank_rows dumps and compare it with the public ranker on the same rows.

    python EXP/EXP002/ranker_rows/train_e1.py --rows DIR [--out EXP/EXP002/ranker_rows/e1] [--seeds 0 1 2]

Rows: one per kept candidate (top-200 by the public ranker + every truth row) with mid, y, pub_score, pid, formula and
the 252 engine + fe_v4 features. Leak guards:
  * pid is dropped and every engine *_rank feature is recomputed order-free inside the molecule (average ties): the
    engine's stable-argsort ranks fall back to pool row order, and training structures come first in the pool, so raw
    ranks favour any train structure (the simulated truth always is one);
  * folds are GroupKFold by molecule (one molecule = one held-out structure).
Metric: MRR@25 over ALL molecules on metric-key-unique lists (a molecule whose truth was not kept counts 0), model vs
pub_score, paired bootstrap. Writes report.json, oof.parquet, model_seed<k>.txt (refit on all rows), features.json.
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np
import pandas as pd

ID_COLS = ["mid", "cand", "y", "pub_score", "lib_max_mol", "pid", "formula"]


def load_rows(d: Path) -> pd.DataFrame:
    return pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(str(d / "rank_rows_*.parquet")))], ignore_index=True)


def order_free_ranks(df: pd.DataFrame) -> pd.DataFrame:
    """Every *_rank column -> average-tie rank in [0, 1] of the same column within the molecule (0 = smallest rank
    value = best), computed from the engine rank itself so the direction is kept but pool-order tie breaks vanish."""
    out = df.copy()
    g = out.groupby("mid", sort=False)
    for c in [c for c in out.columns if c.endswith("_rank") and c not in ID_COLS]:
        r = g[c].rank(method="average")
        n = g[c].transform("size").clip(lower=2)
        out[c] = (r - 1) / (n - 1)
    return out


def features(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in ID_COLS]


def mrr(df: pd.DataFrame, score: str, mids: list, k: int = 25) -> np.ndarray:
    """Reciprocal rank of the first truth row in score order. Rows are candidates, not unique metric keys, so a
    non-truth key that appears twice above the truth costs one extra position (same for both scorers)."""
    d = df.sort_values(["mid", score], ascending=[True, False], kind="stable")
    d = d.assign(pos=d.groupby("mid").cumcount() + 1)
    first = d[d.y == 1].groupby("mid").pos.min()
    rr = (1.0 / first).where(first <= k, 0.0)
    return np.asarray([float(rr.get(m, 0.0)) for m in mids])


def boot(a, b, n=2000, seed=0):
    d = a - b
    bs = d[np.random.default_rng(seed).integers(0, len(d), (n, len(d)))].mean(1)
    return [round(float(d.mean()), 4), round(float(np.quantile(bs, 0.025)), 4), round(float(np.quantile(bs, 0.975)), 4)]


def fit(train: pd.DataFrame, feats: list[str], seed: int, rounds: int = 500):
    import lightgbm as lgb
    train = train.sort_values("mid", kind="stable")
    grp = train.groupby("mid", sort=False).size().to_numpy()
    params = dict(objective="lambdarank", metric="None", learning_rate=0.03, num_leaves=63, min_data_in_leaf=40,
                  feature_fraction=0.7, bagging_fraction=0.8, bagging_freq=1, lambda_l2=1.0,
                  lambdarank_truncation_level=30, label_gain=[0, 1], seed=seed, verbose=-1)
    return lgb.train(params, lgb.Dataset(train[feats].astype(np.float32), label=train.y.astype(int), group=grp),
                     num_boost_round=rounds)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "e1")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--folds", type=int, default=5)
    a = ap.parse_args(argv)
    from sklearn.model_selection import GroupKFold
    df = order_free_ranks(load_rows(a.rows))
    feats = features(df)
    mids = sorted(df.mid.unique())
    has_t = set(df.mid[df.y == 1])
    base = mrr(df, "pub_score", mids)
    rep = dict(n_mols=len(mids), n_rows=len(df), n_feats=len(feats), truth_kept=len(has_t),
               public_mrr25=round(float(base.mean()), 4), seeds={})
    oof = pd.DataFrame({"mid": mids, "public": base})
    for seed in a.seeds:
        df["s"] = np.nan
        for tr, te in GroupKFold(n_splits=a.folds, shuffle=True, random_state=seed).split(df, groups=df.mid):
            t = df.iloc[tr]
            m = fit(t[t.mid.isin(has_t)], feats, seed)
            df.iloc[te, df.columns.get_loc("s")] = m.predict(df.iloc[te][feats].astype(np.float32))
        s = mrr(df, "s", mids)
        oof[f"seed{seed}"] = s
        rep["seeds"][seed] = dict(mrr25=round(float(s.mean()), 4), top1=round(float((s == 1).mean()), 4),
                                  delta_vs_public=boot(s, base, seed=seed))
    mean = oof[[c for c in oof if c.startswith("seed")]].mean(axis=1).to_numpy()
    rep["delta_mean_vs_public"] = boot(mean, base)
    a.out.mkdir(parents=True, exist_ok=True)
    for seed in a.seeds:
        fit(df[df.mid.isin(has_t)], feats, seed).save_model(str(a.out / f"model_seed{seed}.txt"))
    (a.out / "features.json").write_text(json.dumps(feats), encoding="utf-8")
    oof.to_parquet(a.out / "oof.parquet", index=False)
    (a.out / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("n_mols", "truth_kept", "public_mrr25", "delta_mean_vs_public")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
