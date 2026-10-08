"""H02 explosive path — CSI:FingerID-lite fill (no neural net).

When the true structure is missing from the spectral library, remaining
25-list slots are filled by ranking a formula-matched candidate list
(library isomers + `StructureIndex` formula→SMILES + optional extras)
against a consensus Morgan/MACCS fingerprint of modified-cosine neighbors.

This is not MSNovelist / not a 30B generator. It cannot invent SMILES
that are absent from the candidate list. `propose_smiles` with no
candidates still returns [] (honest). PubChem is not scraped.
"""

from __future__ import annotations

from typing import Any, Sequence

from legacy.fingerprint_rank import (
    DEFAULT_METHOD,
    fill_by_fingerprint,
    gather_candidates,
    unique_smiles,
)
from legacy.formula import canonical_formula, formula_from_smiles

K_DEFAULT = 25


def _filter_formula(candidates: Sequence[str] | None, formula: str | None) -> list[str]:
    want = canonical_formula(formula) if formula else None
    raw = unique_smiles(candidates)
    if not want:
        return raw
    out: list[str] = []
    for smi in raw:
        got = formula_from_smiles(smi)
        if got == want:
            out.append(smi)
    return out


def propose_smiles(
    formula: str,
    fingerprint: Any | None = None,
    k: int = K_DEFAULT,
    spectrum: Any | None = None,
    *,
    candidates: Sequence[str] | None = None,
    neighbor_smiles: Sequence[str] | None = None,
    neighbor_weights: Sequence[float] | None = None,
) -> list[str]:
    """Rank formula-matched candidate SMILES by consensus fingerprint.

    Without ``candidates`` this cannot invent structures (returns []).
    ``spectrum`` is reserved; neighbors should already be retrieved via
    the m/z index + modified cosine.
    """
    _ = spectrum
    pool = _filter_formula(candidates, formula)
    if not pool:
        return []
    return fill_by_fingerprint(
        [],
        pool,
        k=int(k),
        fingerprint=fingerprint,
        neighbor_smiles=neighbor_smiles,
        neighbor_weights=neighbor_weights,
        method=DEFAULT_METHOD,
    )


def fill_slots(
    prefix: Sequence[str],
    formula: str,
    k: int = K_DEFAULT,
    *,
    candidates: Sequence[str] | None = None,
    fingerprint: Any | None = None,
    neighbor_smiles: Sequence[str] | None = None,
    neighbor_weights: Sequence[float] | None = None,
    extra_smiles: Sequence[str] | None = None,
    structure_index: Any | None = None,
    index: Any | None = None,
    query_formulas: set[str] | None = None,
    query_mzs: Sequence[float] | None = None,
    query_adducts: Sequence[str] | None = None,
    loose_window_da: float | None = None,
    loose_window_ppm: float | None = None,
    exclude_keys: set[str] | None = None,
) -> list[str]:
    """Keep the library prefix; fill leftover slots from fingerprint rank.

    With no candidates / extras / library index / structure index, this is
    prefix-only (does not pad with fake generated SMILES).
    """
    pool = list(candidates or [])
    if extra_smiles or index is not None or structure_index is not None:
        kwargs: dict[str, Any] = {
            "index": index,
            "query_formulas": query_formulas,
            "query_mzs": query_mzs,
            "query_adducts": query_adducts,
            "extra_smiles": extra_smiles,
            "structure_index": structure_index,
            "exclude_keys": exclude_keys,
        }
        if loose_window_da is not None:
            kwargs["loose_window_da"] = loose_window_da
        if loose_window_ppm is not None:
            kwargs["loose_window_ppm"] = loose_window_ppm
        pool = list(gather_candidates(**kwargs)) + pool
    pool = _filter_formula(pool, formula) if formula else unique_smiles(pool)
    if not pool and not neighbor_smiles and fingerprint is None:
        return unique_smiles(prefix)[: int(k)]
    return fill_by_fingerprint(
        prefix,
        pool,
        k=int(k),
        fingerprint=fingerprint,
        neighbor_smiles=neighbor_smiles,
        neighbor_weights=neighbor_weights,
        method=DEFAULT_METHOD,
    )
