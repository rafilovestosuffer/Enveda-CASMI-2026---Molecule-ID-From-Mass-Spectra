"""CSI:FingerID-lite: consensus fingerprints from MS2 neighbors, Tanimoto rank.

No neural net. Query MS2 is compared to an **indexed** library shortlist
(modified cosine). Top neighbors vote a Morgan + MACCS fingerprint
(weighted average, or bitwise majority). Candidate SMILES are then ranked
by Tanimoto to that consensus.

Candidate sources (internet-off; no PubChem scrape):

- (a) library SMILES whose formula is in the H01 predicted set
- (b) library SMILES in a looser precursor m/z window
- optional extras: a formula-matched isomer / structure snapshot
- (c) `StructureIndex` lookup: formula → public isomer SMILES (ChEBI slice)

**Assumption:** a molecule missing from the searchable spectral library is
recoverable only if its SMILES still appears in that candidate list
(library structure row, or the attached formula-isomer DB). Neighbors supply the
fingerprint; they do not have to be the true molecule. Exact library MS2
identity hits stay in front of this fill (high precision). MRR@25 only
cares about the first correct rank.
"""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import MACCSkeys, rdFingerprintGenerator

from legacy.formula import canonical_formula, formula_from_smiles
from legacy.library_index import LibraryIndex
from src.metric import smiles_to_inchikey14
from legacy.structure_index import StructureIndex

RDLogger.DisableLog("rdApp.*")

DEFAULT_MORGAN_RADIUS = 2
DEFAULT_MORGAN_SIZE = 2048
DEFAULT_LOOSE_WINDOW_DA = 2.0
DEFAULT_LOOSE_WINDOW_PPM = 50.0
DEFAULT_N_NEIGHBORS = 16
DEFAULT_MIN_NEIGHBOR_SIM = 0.05
DEFAULT_METHOD = "average"

_MORGAN_GEN = rdFingerprintGenerator.GetMorganGenerator(
    radius=DEFAULT_MORGAN_RADIUS, fpSize=DEFAULT_MORGAN_SIZE
)
_FP_CACHE: dict[str, np.ndarray] = {}


def unique_smiles(smiles: Sequence[str] | None) -> list[str]:
    """Deduplicate by InChIKey14, keep first SMILES."""
    out: list[str] = []
    seen: set[str] = set()
    if not smiles:
        return out
    for raw in smiles:
        if raw is None:
            continue
        text = str(raw).strip()
        if not text:
            continue
        key = smiles_to_inchikey14(text) or f"raw::{text}"
        if key in seen:
            continue
        seen.add(key)
        out.append(text)
    return out


def fingerprint_vector(smiles: str | None) -> np.ndarray | None:
    """Concatenated Morgan (r=2, 2048) + MACCS bit vector as float64."""
    if smiles is None:
        return None
    text = str(smiles).strip()
    if not text:
        return None
    cached = _FP_CACHE.get(text)
    if cached is not None:
        return cached
    mol = Chem.MolFromSmiles(text)
    if mol is None:
        return None
    try:
        morgan = _MORGAN_GEN.GetFingerprint(mol)
        maccs = MACCSkeys.GenMACCSKeys(mol)
    except Exception:
        return None
    n_maccs = int(maccs.GetNumBits())
    a = np.zeros(DEFAULT_MORGAN_SIZE, dtype=np.float64)
    b = np.zeros(n_maccs, dtype=np.float64)
    DataStructs.ConvertToNumpyArray(morgan, a)
    DataStructs.ConvertToNumpyArray(maccs, b)
    vec = np.concatenate([a, b])
    _FP_CACHE[text] = vec
    return vec


def tanimoto(a: np.ndarray | None, b: np.ndarray | None) -> float:
    if a is None or b is None:
        return 0.0
    if a.size == 0 or b.size == 0 or a.size != b.size:
        return 0.0
    num = float(np.dot(a, b))
    den = float(np.sum(a) + np.sum(b) - num)
    if den <= 0.0:
        return 0.0
    return float(max(0.0, min(1.0, num / den)))


def consensus_fingerprint(
    smiles: Sequence[str] | None,
    weights: Sequence[float] | None = None,
    method: str = DEFAULT_METHOD,
) -> np.ndarray | None:
    """Weighted average of neighbor bit vectors; vote thresholds at 0.5."""
    if not smiles:
        return None
    vecs: list[np.ndarray] = []
    wts: list[float] = []
    for i, smi in enumerate(smiles):
        vec = fingerprint_vector(smi)
        if vec is None:
            continue
        if weights is None or i >= len(weights):
            w = 1.0
        else:
            try:
                w = float(weights[i])
            except (TypeError, ValueError):
                w = 1.0
            if not np.isfinite(w) or w < 0.0:
                w = 0.0
        vecs.append(vec)
        wts.append(w)
    if not vecs:
        return None
    stacked = np.stack(vecs, axis=0)
    w_arr = np.asarray(wts, dtype=np.float64)
    if float(w_arr.sum()) <= 0.0:
        w_arr = np.ones_like(w_arr)
    avg = np.average(stacked, axis=0, weights=w_arr)
    mode = (method or DEFAULT_METHOD).strip().lower()
    if mode == "vote":
        return (avg >= 0.5).astype(np.float64)
    return np.asarray(avg, dtype=np.float64)


def rank_by_tanimoto(
    candidates: Sequence[str],
    query_fp: np.ndarray | None,
) -> list[str]:
    """Highest Tanimoto first. Invalid SMILES sort last. Deduped."""
    ordered = unique_smiles(candidates)
    if query_fp is None:
        return ordered
    scored: list[tuple[float, str]] = []
    for smi in ordered:
        vec = fingerprint_vector(smi)
        scored.append((tanimoto(query_fp, vec) if vec is not None else -1.0, smi))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [smi for _, smi in scored]


def _formula_in_query(smiles: str, query_formulas: set[str]) -> bool:
    if not query_formulas:
        return True
    form = formula_from_smiles(smiles)
    return bool(form) and form in query_formulas


def library_smiles_for_formulas(
    index: LibraryIndex | None,
    query_formulas: set[str],
    *,
    exclude_keys: set[str] | None = None,
) -> list[str]:
    """(a) unique library SMILES whose stored formula is in the predicted set."""
    if index is None or len(index) == 0 or not query_formulas:
        return []
    blocked = exclude_keys or set()
    out: list[str] = []
    seen: set[str] = set()
    smiles = index.smiles.tolist()
    formulas = index.formula.tolist() if index.formula is not None else [""] * len(index)
    for smi, raw_f in zip(smiles, formulas):
        text = str(smi).strip()
        if not text:
            continue
        form = canonical_formula(str(raw_f)) or str(raw_f).strip()
        if form not in query_formulas:
            continue
        key = smiles_to_inchikey14(text) or f"raw::{text}"
        if key in seen or key in blocked:
            continue
        seen.add(key)
        out.append(text)
    return out


def library_smiles_in_window(
    index: LibraryIndex | None,
    query_mzs: Sequence[float],
    query_adducts: Sequence[str],
    *,
    window_da: float = DEFAULT_LOOSE_WINDOW_DA,
    window_ppm: float = DEFAULT_LOOSE_WINDOW_PPM,
    exclude_keys: set[str] | None = None,
) -> list[str]:
    """(b) unique library SMILES in a looser precursor window (indexed)."""
    if index is None or len(index) == 0:
        return []
    blocked = exclude_keys or set()
    out: list[str] = []
    seen: set[str] = set()
    n = min(len(query_mzs), len(query_adducts) if query_adducts is not None else 0)
    if query_adducts is None:
        adds: list[str] = [""] * len(query_mzs)
        n = len(query_mzs)
    else:
        adds = list(query_adducts)
    for i, qmz in enumerate(query_mzs):
        if qmz is None:
            continue
        try:
            mz_f = float(qmz)
        except (TypeError, ValueError):
            continue
        if not np.isfinite(mz_f):
            continue
        adduct = adds[i] if i < len(adds) else ""
        idxs = index.query_indices(
            mz_f, adduct, window_da=float(window_da), window_ppm=float(window_ppm)
        )
        for pos in idxs.tolist():
            text = str(index.smiles[int(pos)]).strip()
            if not text:
                continue
            key = smiles_to_inchikey14(text) or f"raw::{text}"
            if key in seen or key in blocked:
                continue
            seen.add(key)
            out.append(text)
    return out


def gather_candidates(
    *,
    index: LibraryIndex | None = None,
    query_formulas: set[str] | None = None,
    query_mzs: Sequence[float] | None = None,
    query_adducts: Sequence[str] | None = None,
    extra_smiles: Sequence[str] | None = None,
    structure_index: StructureIndex | None = None,
    loose_window_da: float = DEFAULT_LOOSE_WINDOW_DA,
    loose_window_ppm: float = DEFAULT_LOOSE_WINDOW_PPM,
    exclude_keys: set[str] | None = None,
) -> list[str]:
    """Formula-matched library SMILES, looser mz window, isomer DB, extras.

    ``exclude_keys`` drops matching InChIKey14 rows from the **spectral
    library** only. Structure-index / extra SMILES are kept (leave-library-out
    recovery).
    """
    formulas = set(query_formulas or ())
    blocked = exclude_keys or set()
    parts: list[str] = []
    parts.extend(
        library_smiles_for_formulas(index, formulas, exclude_keys=blocked)
    )
    parts.extend(
        library_smiles_in_window(
            index,
            list(query_mzs or ()),
            list(query_adducts or ()),
            window_da=loose_window_da,
            window_ppm=loose_window_ppm,
            exclude_keys=blocked,
        )
    )
    if structure_index is not None:
        parts.extend(structure_index.smiles_for_formulas(formulas))
    for smi in extra_smiles or ():
        text = str(smi).strip() if smi is not None else ""
        if not text:
            continue
        if not _formula_in_query(text, formulas):
            continue
        parts.append(text)
    return unique_smiles(parts)


def fill_by_fingerprint(
    prefix: Sequence[str],
    candidates: Sequence[str],
    *,
    k: int = 25,
    fingerprint: Any | None = None,
    neighbor_smiles: Sequence[str] | None = None,
    neighbor_weights: Sequence[float] | None = None,
    method: str = DEFAULT_METHOD,
) -> list[str]:
    """Keep high-precision prefix; Tanimoto-fill remaining unique SMILES.

    If no consensus fingerprint can be built, leftover candidates keep
    gather order (formula hits, then window, then extras).
    """
    cap = max(0, int(k))
    out = unique_smiles(prefix)[:cap]
    if len(out) >= cap:
        return out
    query_fp: np.ndarray | None
    if fingerprint is None:
        query_fp = None
    elif isinstance(fingerprint, np.ndarray):
        query_fp = fingerprint
    else:
        query_fp = np.asarray(fingerprint, dtype=np.float64)
        if query_fp.ndim != 1 or query_fp.size == 0:
            query_fp = None
    if query_fp is None:
        query_fp = consensus_fingerprint(
            neighbor_smiles, neighbor_weights, method=method
        )
    rest = unique_smiles(candidates)
    prefix_keys = {smiles_to_inchikey14(s) or f"raw::{s}" for s in out}
    rest = [s for s in rest if (smiles_to_inchikey14(s) or f"raw::{s}") not in prefix_keys]
    if query_fp is not None:
        rest = rank_by_tanimoto(rest, query_fp)
    out.extend(rest)
    return unique_smiles(out)[:cap]


def top_neighbor_smiles(
    pairs: Sequence[tuple[str, float]],
    *,
    n_neighbors: int = DEFAULT_N_NEIGHBORS,
    min_sim: float = DEFAULT_MIN_NEIGHBOR_SIM,
) -> tuple[list[str], list[float]]:
    """Highest modified-cosine library spectra first (repeats allowed for vote)."""
    usable = [
        (str(smi), float(sim))
        for smi, sim in pairs
        if smi and str(smi).strip() and np.isfinite(float(sim)) and float(sim) >= float(min_sim)
    ]
    usable.sort(key=lambda item: -item[1])
    k = max(0, int(n_neighbors))
    picked = usable[:k] if k else usable
    return [s for s, _ in picked], [w for _, w in picked]
