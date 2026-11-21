"""MRR@25 with RDKit tautomer canonicalization then InChIKey14.

Competition pin: RDKit 2026.03.3 (PyPI: rdkit==2026.3.3).
Match is connectivity only (first 14 characters of the InChIKey), so stereo
and remaining tautomer differences after canonicalization are ignored.

This is a local harness implementation of the published evaluation description.
If Kaggle later publishes the exact metric source, replace this file with that
code rather than improvising a second variant.
"""

from __future__ import annotations

from typing import Iterable, Sequence

from rdkit import Chem, RDLogger
from rdkit.Chem.inchi import MolToInchiKey
from rdkit.Chem.MolStandardize import rdMolStandardize

RDLogger.DisableLog("rdApp.*")

_TAUTOMER_ENUMERATOR = rdMolStandardize.TautomerEnumerator()
K_DEFAULT = 25
_IK_SENTINEL = object()
_IK_CACHE: dict[str, str | None] = {}


def canonicalize_mol(mol: Chem.Mol | None) -> Chem.Mol | None:
    if mol is None:
        return None
    try:
        out = _TAUTOMER_ENUMERATOR.Canonicalize(mol)
    except Exception:
        return mol
    return out if out is not None else mol


def smiles_to_inchikey14(smiles: str | None) -> str | None:
    """Return the 14-character InChIKey connectivity block, or None if invalid."""
    if smiles is None:
        return None
    text = str(smiles).strip()
    if not text:
        return None
    cached = _IK_CACHE.get(text, _IK_SENTINEL)
    if cached is not _IK_SENTINEL:
        return cached  # type: ignore[return-value]
    mol = Chem.MolFromSmiles(text)
    if mol is None:
        _IK_CACHE[text] = None
        return None
    # 21 Nov 2026: the published scorer (metric/casmi-mean-reciprocal-rank v13) strips stereochemistry BEFORE the
    # tautomer canonicalisation; a stereocentre can pin a double bond and change the canonical tautomer otherwise.
    Chem.RemoveStereochemistry(mol)
    mol = canonicalize_mol(mol)
    if mol is None:
        _IK_CACHE[text] = None
        return None
    try:
        key = MolToInchiKey(mol)
    except Exception:
        _IK_CACHE[text] = None
        return None
    if not key or len(key) < 14:
        _IK_CACHE[text] = None
        return None
    out = key[:14]
    _IK_CACHE[text] = out
    return out


def parse_ranked_smiles(cell: object, k: int = K_DEFAULT) -> list[str]:
    if cell is None:
        return []
    if isinstance(cell, float) and cell != cell:  # NaN
        return []
    parts = [p.strip() for p in str(cell).split(";") if p.strip()]
    return parts[:k]


def reciprocal_rank(
    pred_smiles: Sequence[str],
    true_smiles: str,
    k: int = K_DEFAULT,
) -> float:
    true_key = smiles_to_inchikey14(true_smiles)
    if true_key is None:
        return 0.0
    seen: set[str] = set()
    for i, smi in enumerate(pred_smiles[:k], start=1):
        pred_key = smiles_to_inchikey14(smi)
        if pred_key is None or pred_key in seen:
            continue
        seen.add(pred_key)
        if pred_key == true_key:
            return 1.0 / i
    return 0.0


def mrr_at_k(
    predictions: Iterable[Sequence[str]],
    labels: Iterable[str],
    k: int = K_DEFAULT,
) -> float:
    preds = list(predictions)
    labs = list(labels)
    if len(preds) != len(labs):
        raise ValueError("predictions and labels length mismatch")
    if not labs:
        return 0.0
    return sum(reciprocal_rank(p, y, k=k) for p, y in zip(preds, labs)) / len(labs)
