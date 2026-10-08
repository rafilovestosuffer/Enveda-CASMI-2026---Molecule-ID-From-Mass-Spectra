"""Precursor m/z (+ adduct) index for library retrieval.

Each query compares only a narrow Da/ppm window (optionally the matching
adduct bucket), then MS2 ranks that shortlist. Peak arrays are stored
**once**. `LibraryRanker.fit` must not keep a second copy of the source
frame's peak lists.

This is required before the library can grow: O(n) modified-cosine vs
1e5–1e6 spectra will miss the 9h notebook budget.

RAM assumption (9h notebook, CPU, peaks stored once as float64):

- ~`n_spectra * (8 B mz + SMILES/adduct/formula pointers + n_peaks * 16 B)`
- 10k spectra × 256 peaks ≈ **~40 MB** peaks + a few MB metadata
- 100k spectra ≈ **~0.4 GB** — memory-OK; full-library cosine is not time-OK
- 2.5e6 train rows / ALL_GNPS: attach a slice or the same index; never
  scan every spectrum per query

Swap a larger dump later by replacing `data/external/public_library.parquet`
(or the attached Kaggle dataset) and rebuilding this index **once** at
notebook start.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from legacy.formula import canonical_formula, formula_from_smiles, normalize_adduct
from src.io_utils import discover_columns
from legacy.spectrum_sim import extract_peak_lists, prepare_peaks

DEFAULT_WINDOW_DA = 0.5
DEFAULT_WINDOW_PPM = 20.0
DEFAULT_BUCKET_DA = 1.0
DEFAULT_MAX_CANDIDATES = 256
DEFAULT_N_NEIGHBORS = 64
EMPTY_PEAKS = np.zeros((0, 2), dtype=np.float64)


def _canon_adduct(raw: Any) -> str:
    text = "" if raw is None else str(raw).strip()
    if not text or text.lower() in {"nan", "none", "n/a", "na"}:
        return ""
    return normalize_adduct(text) or text


def _formula_cell(smiles: Any, raw_formula: Any) -> str:
    text = "" if raw_formula is None else str(raw_formula).strip()
    if not text or text.lower() in {"nan", "none", "n/a", "na"}:
        text = formula_from_smiles(str(smiles) if smiles is not None else "") or ""
    return canonical_formula(text) or text


def window_half_width(
    mz: float,
    window_da: float = DEFAULT_WINDOW_DA,
    window_ppm: float = DEFAULT_WINDOW_PPM,
) -> float:
    """Half-window in Da: max of absolute Da and ppm-at-mz."""
    mz_f = abs(float(mz))
    da = float(window_da) if window_da and window_da > 0 else 0.0
    ppm_da = mz_f * float(window_ppm) * 1e-6 if window_ppm and window_ppm > 0 else 0.0
    return max(da, ppm_da, 1e-12)


def estimate_ram_bytes(
    n_spectra: int,
    mean_peaks: float = 64.0,
    smiles_bytes: int = 80,
) -> int:
    """Order-of-magnitude RAM if peak arrays are held once (not twice)."""
    n = max(0, int(n_spectra))
    peaks = n * float(mean_peaks) * 16.0
    meta = n * (8 + 8 + 32 + int(smiles_bytes) + 24)
    return int(peaks + meta)


@dataclass
class LibraryIndex:
    """Sorted precursor-mz arrays plus Da / adduct buckets.

    Attributes are parallel. `peaks[i]` is the only in-memory copy of that
    spectrum's peak list.
    """

    mz: np.ndarray
    smiles: np.ndarray
    adduct: np.ndarray
    formula: np.ndarray
    peaks: np.ndarray
    window_da: float = DEFAULT_WINDOW_DA
    window_ppm: float = DEFAULT_WINDOW_PPM
    bucket_da: float = DEFAULT_BUCKET_DA
    max_candidates: int = DEFAULT_MAX_CANDIDATES
    n_neighbors: int = DEFAULT_N_NEIGHBORS
    prefer_adduct: bool = True
    da_buckets: dict[int, np.ndarray] = field(default_factory=dict)
    adduct_positions: dict[str, np.ndarray] = field(default_factory=dict)
    last_n_candidates: int = 0
    last_n_bucket_spectra: int = 0
    last_used_window: bool = False
    last_method: str = ""

    def __len__(self) -> int:
        return int(self.mz.shape[0]) if self.mz is not None else 0

    def ram_bytes_estimate(self, mean_peaks: float | None = None) -> int:
        if mean_peaks is None:
            n_peaks = 0
            for pk in self.peaks.tolist() if self.peaks is not None else []:
                if isinstance(pk, np.ndarray) and pk.ndim == 2:
                    n_peaks += int(pk.shape[0])
            mean_peaks = (n_peaks / len(self)) if len(self) else 0.0
        return estimate_ram_bytes(len(self), mean_peaks=mean_peaks)

    def half_width(self, mz: float) -> float:
        return window_half_width(mz, self.window_da, self.window_ppm)

    def da_bucket_id(self, mz: float) -> int:
        width = float(self.bucket_da) if self.bucket_da and self.bucket_da > 0 else 1.0
        return int(math.floor(float(mz) / width))

    def buckets_for_query(self, mz: float) -> list[int]:
        half = self.half_width(mz)
        width = float(self.bucket_da) if self.bucket_da and self.bucket_da > 0 else 1.0
        lo = int(math.floor((float(mz) - half) / width))
        hi = int(math.floor((float(mz) + half) / width))
        if hi < lo:
            lo, hi = hi, lo
        return list(range(lo, hi + 1))

    def _mz_window_on(self, positions: np.ndarray, qmz: float, half: float) -> np.ndarray:
        if positions is None or positions.size == 0:
            return np.zeros(0, dtype=np.int64)
        keys = self.mz[positions]
        lo = int(np.searchsorted(keys, qmz - half, side="left"))
        hi = int(np.searchsorted(keys, qmz + half, side="right"))
        if hi <= lo:
            return np.zeros(0, dtype=np.int64)
        return positions[lo:hi].astype(np.int64, copy=False)

    def _from_da_buckets(self, qmz: float, half: float) -> np.ndarray:
        parts: list[np.ndarray] = []
        n_bucket = 0
        for bid in self.buckets_for_query(qmz):
            idxs = self.da_buckets.get(bid)
            if idxs is None or idxs.size == 0:
                continue
            n_bucket += int(idxs.size)
            parts.append(idxs)
        self.last_n_bucket_spectra = n_bucket
        if not parts:
            return np.zeros(0, dtype=np.int64)
        cand = np.concatenate(parts)
        if cand.size == 0:
            return np.zeros(0, dtype=np.int64)
        delta = np.abs(self.mz[cand] - qmz)
        return cand[delta <= half].astype(np.int64, copy=False)

    def _neighbor_fallback(self, qmz: float, adduct: str) -> np.ndarray:
        n = len(self)
        if n == 0:
            return np.zeros(0, dtype=np.int64)
        k = max(1, int(self.n_neighbors))
        if adduct and adduct in self.adduct_positions:
            pos = self.adduct_positions[adduct]
            if pos.size:
                keys = self.mz[pos]
                mid = int(np.searchsorted(keys, qmz))
                lo = max(0, mid - k)
                hi = min(int(pos.size), mid + k)
                return pos[lo:hi].astype(np.int64, copy=False)
        mid = int(np.searchsorted(self.mz, qmz))
        lo = max(0, mid - k)
        hi = min(n, mid + k)
        return np.arange(lo, hi, dtype=np.int64)

    def _cap(self, indices: np.ndarray, qmz: float, adduct: str) -> np.ndarray:
        cap = int(self.max_candidates) if self.max_candidates else 0
        if cap <= 0 or indices.size <= cap:
            return indices
        delta = np.abs(self.mz[indices] - qmz)
        if adduct:
            miss = (self.adduct[indices] != adduct).astype(np.int8)
        else:
            miss = np.zeros(indices.size, dtype=np.int8)
        order = np.lexsort((delta, miss))
        return indices[order[:cap]]

    def query_indices(
        self,
        mz: float,
        adduct: str | None = None,
        *,
        window_da: float | None = None,
        window_ppm: float | None = None,
    ) -> np.ndarray:
        """Integer positions into the parallel arrays. Never the full library.

        Records `last_n_candidates` / `last_used_window` / `last_method` for tests.
        """
        self.last_n_candidates = 0
        self.last_n_bucket_spectra = 0
        self.last_used_window = False
        self.last_method = "empty"
        n = len(self)
        if n == 0 or mz is None:
            return np.zeros(0, dtype=np.int64)
        try:
            qmz = float(mz)
        except (TypeError, ValueError):
            return np.zeros(0, dtype=np.int64)
        if not math.isfinite(qmz):
            return np.zeros(0, dtype=np.int64)

        da = self.window_da if window_da is None else float(window_da)
        ppm = self.window_ppm if window_ppm is None else float(window_ppm)
        half = window_half_width(qmz, da, ppm)
        qadd = _canon_adduct(adduct) if adduct else ""

        picked = np.zeros(0, dtype=np.int64)
        method = "mz_window"
        if self.prefer_adduct and qadd and qadd in self.adduct_positions:
            picked = self._mz_window_on(self.adduct_positions[qadd], qmz, half)
            if picked.size:
                method = "adduct_mz"
        if picked.size == 0:
            picked = self._from_da_buckets(qmz, half)
            method = "mz_window" if picked.size else method
            if picked.size == 0:
                picked = self._mz_window_on(np.arange(n, dtype=np.int64), qmz, half)
                method = "mz_window" if picked.size else method

        if picked.size:
            self.last_used_window = True
            self.last_method = method
            picked = self._cap(np.unique(picked), qmz, qadd)
            self.last_n_candidates = int(picked.size)
            return picked

        picked = self._neighbor_fallback(qmz, qadd)
        self.last_used_window = False
        self.last_method = "neighbor_fallback"
        picked = self._cap(picked, qmz, qadd)
        self.last_n_candidates = int(picked.size)
        return picked


def _peak_object_array(peak_lists: list[Any], n: int) -> np.ndarray:
    out = np.empty(n, dtype=object)
    for i in range(n):
        pk = peak_lists[i] if i < len(peak_lists) else None
        if isinstance(pk, np.ndarray) and pk.ndim == 2 and pk.shape[1] >= 2:
            out[i] = np.ascontiguousarray(pk[:, :2], dtype=np.float64)
        else:
            out[i] = EMPTY_PEAKS
    return out


def build_library_index(
    df: pd.DataFrame,
    *,
    config: dict[str, Any] | None = None,
    window_da: float | None = None,
    window_ppm: float | None = None,
    bucket_da: float | None = None,
    max_candidates: int | None = None,
    n_neighbors: int | None = None,
    prefer_adduct: bool | None = None,
    cols: dict[str, str | None] | None = None,
) -> LibraryIndex:
    """Build the index from a library table. Peak lists are copied **once**."""
    cfg = config or {}
    icfg = cfg.get("library_index") or {}
    scfg = cfg.get("spectrum") or {}
    da = float(window_da if window_da is not None else icfg.get("window_da", DEFAULT_WINDOW_DA))
    ppm = float(
        window_ppm
        if window_ppm is not None
        else icfg.get("window_ppm", scfg.get("ppm", DEFAULT_WINDOW_PPM))
    )
    bda = float(bucket_da if bucket_da is not None else icfg.get("bucket_da", DEFAULT_BUCKET_DA))
    cap = int(
        max_candidates
        if max_candidates is not None
        else icfg.get("max_candidates", DEFAULT_MAX_CANDIDATES)
    )
    nn = int(
        n_neighbors if n_neighbors is not None else icfg.get("n_neighbors", DEFAULT_N_NEIGHBORS)
    )
    prefer = (
        bool(prefer_adduct)
        if prefer_adduct is not None
        else bool(icfg.get("prefer_adduct", True))
    )

    mapping = cols if cols is not None else discover_columns(df, cfg)
    smiles_col = mapping.get("smiles")
    empty = LibraryIndex(
        mz=np.zeros(0, dtype=np.float64),
        smiles=np.zeros(0, dtype=object),
        adduct=np.zeros(0, dtype=object),
        formula=np.zeros(0, dtype=object),
        peaks=np.zeros(0, dtype=object),
        window_da=da,
        window_ppm=ppm,
        bucket_da=bda,
        max_candidates=cap,
        n_neighbors=nn,
        prefer_adduct=prefer,
    )
    if smiles_col is None or smiles_col not in df.columns:
        return empty
    work = df.dropna(subset=[smiles_col])
    work = work[work[smiles_col].astype(str).str.strip() != ""]
    if work.empty:
        return empty

    n = int(len(work))
    smiles = work[smiles_col].astype(str).to_numpy(dtype=object)
    mz_col = mapping.get("precursor_mz")
    if mz_col and mz_col in work.columns:
        mz_raw = pd.to_numeric(work[mz_col], errors="coerce").to_numpy(dtype=float)
    else:
        mz_raw = np.full(n, np.nan, dtype=float)

    add_col = mapping.get("adduct")
    if add_col and add_col in work.columns:
        adduct = np.array([_canon_adduct(x) for x in work[add_col].tolist()], dtype=object)
    else:
        adduct = np.array([""] * n, dtype=object)

    form_col = mapping.get("formula")
    if form_col and form_col in work.columns:
        raw_f = work[form_col].astype(str).tolist()
    else:
        raw_f = [""] * n
    formula = np.array(
        [_formula_cell(s, f) for s, f in zip(smiles.tolist(), raw_f)],
        dtype=object,
    )

    peaks_col = mapping.get("peaks")
    mz_peaks_col = mapping.get("ms2_mzs")
    int_col = mapping.get("ms2_intensities")
    peaks_seq = work[peaks_col].tolist() if peaks_col and peaks_col in work.columns else None
    mz_seq = work[mz_peaks_col].tolist() if mz_peaks_col and mz_peaks_col in work.columns else None
    int_seq = work[int_col].tolist() if int_col and int_col in work.columns else None
    max_peaks = int(scfg.get("max_peaks", 256))
    min_rel = float(scfg.get("min_rel_intensity", 0.01))
    if peaks_seq is None and mz_seq is None:
        peak_lists = [EMPTY_PEAKS] * n
    else:
        raw_peaks = extract_peak_lists(n, peaks=peaks_seq, mzs=mz_seq, intensities=int_seq)
        peak_lists = [
            prepare_peaks(pk, max_peaks=max_peaks, min_rel_intensity=min_rel) for pk in raw_peaks
        ]
    peaks = _peak_object_array(peak_lists, n)

    mask = np.isfinite(mz_raw)
    mz_vals = mz_raw[mask]
    order = np.argsort(mz_vals, kind="mergesort")
    mz_sorted = np.ascontiguousarray(mz_vals[order], dtype=np.float64)
    smiles_sorted = smiles[mask][order]
    adduct_sorted = adduct[mask][order]
    formula_sorted = formula[mask][order]
    peaks_sorted = peaks[mask][order]

    index = LibraryIndex(
        mz=mz_sorted,
        smiles=smiles_sorted,
        adduct=adduct_sorted,
        formula=formula_sorted,
        peaks=peaks_sorted,
        window_da=da,
        window_ppm=ppm,
        bucket_da=bda,
        max_candidates=cap,
        n_neighbors=nn,
        prefer_adduct=prefer,
    )
    _fill_buckets(index)
    return index


def _fill_buckets(index: LibraryIndex) -> None:
    n = len(index)
    da_buckets: dict[int, list[int]] = {}
    adduct_pos: dict[str, list[int]] = {}
    width = float(index.bucket_da) if index.bucket_da and index.bucket_da > 0 else 1.0
    for i in range(n):
        mz = float(index.mz[i])
        bid = int(math.floor(mz / width))
        da_buckets.setdefault(bid, []).append(i)
        key = str(index.adduct[i])
        adduct_pos.setdefault(key, []).append(i)
    index.da_buckets = {k: np.asarray(v, dtype=np.int64) for k, v in da_buckets.items()}
    index.adduct_positions = {k: np.asarray(v, dtype=np.int64) for k, v in adduct_pos.items()}
