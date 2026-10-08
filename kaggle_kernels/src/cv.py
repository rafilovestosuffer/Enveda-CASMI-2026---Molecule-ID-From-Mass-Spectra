"""Molecule-level CV: split by InChIKey14 (and scaffold), never by row."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable

import numpy as np
import pandas as pd

from src.metric import smiles_to_inchikey14

try:
    from rdkit import Chem
    from rdkit.Chem.Scaffolds import MurckoScaffold
except Exception:  # pragma: no cover - rdkit is required in this repo
    Chem = None
    MurckoScaffold = None


def scaffold_smiles(smiles: str) -> str | None:
    if Chem is None or MurckoScaffold is None:
        return None
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    try:
        scaf = MurckoScaffold.MurckoScaffoldSmiles(mol=mol)
    except Exception:
        return None
    return scaf or None


def _as_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and value != value):
        return ""
    return str(value)


def _normalize_inchikey14(value: Any) -> str | None:
    text = _as_text(value).strip()
    if len(text) >= 14:
        return text[:14]
    return None


def _unique_map(values: Iterable[str], fn) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for value in values:
        if value not in out:
            out[value] = fn(value)
    return out


def molecule_table(
    df: pd.DataFrame,
    id_col: str,
    smiles_col: str,
    inchikey14_col: str | None = None,
) -> pd.DataFrame:
    """One row per InChIKey14. Row-level duplicates collapse into the same unit.

    Vectorized: unique-SMILES RDKit (or a provided inchikey14 column), then a
    single pass to group ids. Do not iterrows the full train.
    """
    if df.empty:
        return pd.DataFrame(
            columns=["inchikey14", "ids", "smiles", "scaffold", "n_rows"]
        )

    ids = [_as_text(v) for v in df[id_col].tolist()]
    smiles = [_as_text(v) for v in df[smiles_col].tolist()]

    if inchikey14_col and inchikey14_col in df.columns:
        keys = [_normalize_inchikey14(v) for v in df[inchikey14_col].tolist()]
    else:
        key_by_smi = _unique_map(smiles, smiles_to_inchikey14)
        keys = [key_by_smi[s] for s in smiles]

    records: dict[str, dict[str, Any]] = {}
    unkeyed: list[dict[str, Any]] = []
    key_order: list[str] = []
    for mol_id, smi, key in zip(ids, smiles, keys):
        if key is None:
            unkeyed.append(
                {
                    "inchikey14": f"INVALID::{mol_id}",
                    "ids": [mol_id],
                    "smiles": smi,
                    "scaffold": None,
                    "n_rows": 1,
                }
            )
            continue
        rec = records.get(key)
        if rec is None:
            records[key] = {
                "inchikey14": key,
                "ids": [mol_id],
                "smiles": smi,
                "scaffold": None,
                "n_rows": 1,
            }
            key_order.append(key)
        else:
            rec["n_rows"] += 1
            if mol_id not in rec["ids"]:
                rec["ids"].append(mol_id)

    first_smiles = [records[k]["smiles"] for k in key_order]
    scaf_by_smi = _unique_map(first_smiles, scaffold_smiles)
    for key in key_order:
        records[key]["scaffold"] = scaf_by_smi[records[key]["smiles"]]
    for rec in unkeyed:
        rec["scaffold"] = scaffold_smiles(rec["smiles"]) if rec["smiles"] else None

    rows = [records[k] for k in key_order] + unkeyed
    return pd.DataFrame(rows)


def _holdout_keys(mols: pd.DataFrame, frac: float, seed: int) -> list[str]:
    rng = np.random.default_rng(seed)
    keys = mols["inchikey14"].tolist()
    if not keys:
        return []
    n = max(1, int(round(len(keys) * frac))) if frac > 0 else 0
    n = min(n, max(0, len(keys) - 2))
    # Prefer singleton scaffolds so the holdout is closer to "novel molecule".
    scaffolds = mols["scaffold"].fillna("").astype(str).tolist()
    scaffold_counts: dict[str, int] = defaultdict(int)
    for scaf in scaffolds:
        scaffold_counts[scaf] += 1
    key_to_scaf = dict(zip(keys, scaffolds))
    ranked = sorted(keys, key=lambda k: (scaffold_counts[key_to_scaf[k]], k))
    chosen = ranked[:n]
    rng.shuffle(chosen)
    return list(chosen)


def kfold_on_keys(keys: list[str], n_folds: int, seed: int) -> list[list[str]]:
    rng = np.random.default_rng(seed)
    order = list(keys)
    rng.shuffle(order)
    folds: list[list[str]] = [[] for _ in range(n_folds)]
    for i, key in enumerate(order):
        folds[i % n_folds].append(key)
    return folds


def build_cv_payload(
    df: pd.DataFrame,
    id_col: str,
    smiles_col: str,
    n_folds: int = 5,
    novel_holdout_frac: float = 0.15,
    seed: int = 17,
    source: str = "unknown",
    inchikey14_col: str | None = None,
) -> dict[str, Any]:
    mols = molecule_table(
        df, id_col, smiles_col, inchikey14_col=inchikey14_col
    )
    holdout = set(_holdout_keys(mols, novel_holdout_frac, seed))
    remaining = [k for k in mols["inchikey14"].tolist() if k not in holdout]
    fold_keys = kfold_on_keys(remaining, n_folds=n_folds, seed=seed)

    id_by_key = {row.inchikey14: list(row.ids) for row in mols.itertuples()}
    folds = []
    for i, val_keys in enumerate(fold_keys):
        val_set = set(val_keys)
        train_keys = [k for k in remaining if k not in val_set]
        folds.append(
            {
                "fold": i,
                "train_inchikey14": train_keys,
                "val_inchikey14": val_keys,
                "train_ids": [i_ for k in train_keys for i_ in id_by_key[k]],
                "val_ids": [i_ for k in val_keys for i_ in id_by_key[k]],
            }
        )

    holdout_ids = [i_ for k in sorted(holdout) for i_ in id_by_key[k]]
    return {
        "version": "cv_v1",
        "status": "PROPOSED_FREEZE",
        "human_audited": False,
        "split_unit": "InChIKey14",
        "never_split_by": "row",
        "n_folds": n_folds,
        "seed": seed,
        "source": source,
        "n_rows": int(len(df)),
        "n_molecules": int(len(mols)),
        "folds": folds,
        "novel_holdout_inchikey14": sorted(holdout),
        "novel_holdout_ids": holdout_ids,
        "notes": (
            "PROPOSED FREEZE only. Agent must not treat this as frozen. "
            "Rafi must audit leakage (same InChIKey14 on both sides of a fold, "
            "novel holdout structures absent from the library side) then run "
            "python scripts/freeze_cv.py --confirm."
        ),
    }


def assert_no_key_leak(payload: dict[str, Any]) -> None:
    hold = set(payload.get("novel_holdout_inchikey14") or [])
    for fold in payload["folds"]:
        train = set(fold["train_inchikey14"])
        val = set(fold["val_inchikey14"])
        if train & val:
            raise ValueError(f"InChIKey14 leak in fold {fold['fold']}")
        if hold & train or hold & val:
            raise ValueError("novel holdout keys leaked into a fold")
        train_ids = set(fold["train_ids"])
        val_ids = set(fold["val_ids"])
        if train_ids & val_ids:
            raise ValueError(f"id leak in fold {fold['fold']}")
