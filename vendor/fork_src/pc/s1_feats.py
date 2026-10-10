"""S1 (EXP002) PubChem-tier ranker features, shared by training (EXP/EXP002/pc_ranker/train_s1.py) and the
production PubChem channel (probe_core2.probe_one_s1), so both compute exactly the same columns.

rows: one per kept candidate with mid, smiles, fz, fz_rank, part, lsid, lpmid, lpatent, npbits, has_cid
meta: one per molecule with mid, fz_mean, fz_std, best_pool_fz, n_window, n_short
"""

import numpy as np
import pandas as pd

POP_LAM = 0.25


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


# ---- fork-safe inference: LightGBM trees exported to JSON and evaluated in numpy (no OpenMP in forked workers;
# lightgbm's predict inside the PubChem worker pool deadlocked the c006 commit run for 4 h). ----
_MISS = {'None': 0, 'Zero': 1, 'NaN': 2}


def export_trees(booster) -> dict:
    """booster (lightgbm.Booster) -> plain dict of flat per-tree arrays (json-serialisable)."""
    d = booster.dump_model()
    trees = []
    for ti in d['tree_info']:
        feat, thr, dl, mt, left, right, leaf = [], [], [], [], [], [], []

        def walk(n):
            if 'leaf_value' in n:
                leaf.append(float(n['leaf_value']))
                return -len(leaf)                       # leaf j is encoded as -(j + 1)
            i = len(feat)
            feat.append(int(n['split_feature'])); thr.append(float(n['threshold']))
            dl.append(bool(n['default_left'])); mt.append(_MISS[n['missing_type']])
            left.append(0); right.append(0)
            left[i] = walk(n['left_child']); right[i] = walk(n['right_child'])
            return i
        root = walk(ti['tree_structure'])
        trees.append(dict(root=root, feat=feat, thr=thr, dl=dl, mt=mt, left=left, right=right, leaf=leaf))
    return dict(feature_names=d['feature_names'], trees=trees)


class TreeModel:
    """numpy evaluator of export_trees() output; matches lightgbm raw scores for numerical splits."""

    def __init__(self, spec: dict):
        self.names = list(spec['feature_names'])
        self.trees = [{k: (np.asarray(v) if isinstance(v, list) else v) for k, v in t.items()} for t in spec['trees']]

    def feature_name(self):
        return self.names

    def predict(self, X) -> np.ndarray:
        X = np.asarray(X, np.float64)
        out = np.zeros(len(X))
        for t in self.trees:
            if t['root'] < 0:
                out += t['leaf'][-t['root'] - 1]
                continue
            node = np.full(len(X), t['root'], np.int64)
            active = np.ones(len(X), bool)
            while active.any():
                ix = np.where(active)[0]
                nd = node[ix]
                x = X[ix, t['feat'][nd]]
                mt = t['mt'][nd]
                nan = np.isnan(x)
                miss = ((mt == 2) & nan) | ((mt == 1) & (nan | (x == 0.0)))
                xv = np.where(nan, 0.0, x)
                go_left = np.where(miss, t['dl'][nd], xv <= t['thr'][nd])
                nxt = np.where(go_left, t['left'][nd], t['right'][nd])
                node[ix] = nxt
                done = nxt < 0
                out[ix[done]] += t['leaf'][-nxt[done] - 1]
                active[ix[done]] = False
        return out
