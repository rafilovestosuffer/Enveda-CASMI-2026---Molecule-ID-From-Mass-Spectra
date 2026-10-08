"""Weighted fusion of spectral, formula, fingerprint, and precursor-delta scores.

Lexicographic (formula, then MS2, then delta) is the previous default. Fusion
replaces that with a linear score so leave-library-out ranking can trade off
the four terms. High-precision MS2 identity hits can still be forced first.

This is a local ranking tweak, not a competition score.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from src.metric import smiles_to_inchikey14

K_DEFAULT = 25

DEFAULT_WEIGHTS: dict[str, float] = {
    "spectral": 1.0,
    "formula": 3.0,
    "fingerprint": 0.5,
    "precursor_delta": 0.1,
}

WEIGHT_KEYS = ("spectral", "formula", "fingerprint", "precursor_delta")


def normalize_weights(raw: Mapping[str, Any] | None) -> dict[str, float]:
    out = dict(DEFAULT_WEIGHTS)
    if not raw:
        return out
    for key in WEIGHT_KEYS:
        if key not in raw or raw[key] is None:
            continue
        try:
            val = float(raw[key])
        except (TypeError, ValueError):
            continue
        if math.isfinite(val) and val >= 0.0:
            out[key] = val
    return out


def delta_score(delta: float, window_da: float = 0.5) -> float:
    """1.0 at delta=0; decays with the index window (Da)."""
    try:
        d = float(delta)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(d):
        return 0.0
    tau = float(window_da) if window_da and window_da > 0 else 0.5
    return float(math.exp(-max(0.0, d) / tau))


def _unit(value: Any) -> float:
    try:
        val = float(value)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(val):
        return 0.0
    return float(max(0.0, min(1.0, val)))


def fused_score(
    *,
    spectral: float = 0.0,
    formula_agree: float = 0.0,
    fingerprint: float = 0.0,
    delta: float = math.inf,
    weights: Mapping[str, float] | None = None,
    window_da: float = 0.5,
) -> float:
    w = normalize_weights(weights)
    return (
        w["spectral"] * _unit(spectral)
        + w["formula"] * _unit(formula_agree)
        + w["fingerprint"] * _unit(fingerprint)
        + w["precursor_delta"] * delta_score(delta, window_da)
    )


@dataclass(slots=True)
class CandidateScore:
    smiles: str
    spectral: float = 0.0
    formula_agree: float = 0.0
    fingerprint: float = 0.0
    delta: float = math.inf
    identity: bool = False


def _key_of(smiles: str) -> str:
    return smiles_to_inchikey14(smiles) or f"raw::{smiles}"


def merge_candidates(candidates: Sequence[CandidateScore]) -> list[CandidateScore]:
    """Keep one row per InChIKey14: best sim / Tanimoto / formula, closest delta."""
    by_key: dict[str, CandidateScore] = {}
    for raw in candidates:
        smi = str(raw.smiles).strip() if raw.smiles is not None else ""
        if not smi:
            continue
        rec = CandidateScore(
            smiles=smi,
            spectral=float(raw.spectral),
            formula_agree=float(raw.formula_agree),
            fingerprint=float(raw.fingerprint),
            delta=float(raw.delta) if raw.delta is not None else math.inf,
            identity=bool(raw.identity),
        )
        key = _key_of(smi)
        prev = by_key.get(key)
        if prev is None:
            by_key[key] = rec
            continue
        prev.spectral = max(prev.spectral, rec.spectral)
        prev.formula_agree = max(prev.formula_agree, rec.formula_agree)
        prev.fingerprint = max(prev.fingerprint, rec.fingerprint)
        if rec.delta < prev.delta:
            prev.delta = rec.delta
            prev.smiles = rec.smiles
        prev.identity = prev.identity or rec.identity
    return list(by_key.values())


def _lex_tuple(c: CandidateScore) -> tuple:
    d = c.delta if math.isfinite(c.delta) else 1e9
    return (-c.formula_agree, -c.spectral, d, -c.fingerprint, c.smiles)


def _fusion_tuple(
    c: CandidateScore, weights: Mapping[str, float], window_da: float
) -> tuple:
    d = c.delta if math.isfinite(c.delta) else 1e9
    score = fused_score(
        spectral=c.spectral,
        formula_agree=c.formula_agree,
        fingerprint=c.fingerprint,
        delta=c.delta,
        weights=weights,
        window_da=window_da,
    )
    return (-score, -c.spectral, d, -c.fingerprint, c.smiles)


def rank_fused(
    candidates: Sequence[CandidateScore],
    *,
    k: int = K_DEFAULT,
    weights: Mapping[str, float] | None = None,
    window_da: float = 0.5,
    identity_first: bool = True,
    mode: str = "fusion",
) -> list[str]:
    """Order unique SMILES. Identity hits (high MS2) may be forced to the front."""
    cap = max(0, int(k))
    merged = merge_candidates(candidates)
    if not merged or cap == 0:
        return []
    w = normalize_weights(weights)
    use_lex = str(mode or "fusion").strip().lower() == "lex"

    def sort_key(c: CandidateScore) -> tuple:
        if use_lex:
            return _lex_tuple(c)
        return _fusion_tuple(c, w, window_da)

    if identity_first:
        ident = [c for c in merged if c.identity]
        rest = [c for c in merged if not c.identity]
        # Spectral library hits stay ahead of formula-only isomer fills.
        # A larger structure index was burying true library hits (child-010).
        spectral = [c for c in rest if c.spectral > 0]
        structure_only = [c for c in rest if c.spectral <= 0]
        ident.sort(key=sort_key)
        spectral.sort(key=sort_key)
        structure_only.sort(key=sort_key)
        ordered = ident + spectral + structure_only
    else:
        ordered = sorted(merged, key=sort_key)
    out: list[str] = []
    seen: set[str] = set()
    for rec in ordered:
        key = _key_of(rec.smiles)
        if key in seen:
            continue
        seen.add(key)
        out.append(rec.smiles)
        if len(out) >= cap:
            break
    return out
