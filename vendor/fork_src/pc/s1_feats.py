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
