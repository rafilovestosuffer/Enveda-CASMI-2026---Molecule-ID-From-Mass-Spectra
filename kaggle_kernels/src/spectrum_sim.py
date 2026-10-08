"""MS2 peak matching: modified cosine + entropy / intensity-cosine.

Public-library and synthetic spectra only in tests. Do not dump competition
peak lists or SMILES into logs.
"""

from __future__ import annotations

import ast
import json
import math
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

DEFAULT_MZ_TOLERANCE_DA = 0.05
DEFAULT_PPM = 20.0
DEFAULT_MAX_PEAKS = 256
DEFAULT_MIN_REL_INTENSITY = 0.01
_EMPTY = np.zeros((0, 2), dtype=float)


@dataclass(frozen=True, slots=True)
class SpectralScores:
    cosine: float
    modified_cosine: float
    entropy: float
    binned_cosine: float


def match_tolerance_da(
    mz: float,
    mz_tolerance_da: float = DEFAULT_MZ_TOLERANCE_DA,
    ppm: float = DEFAULT_PPM,
) -> float:
    mz_f = abs(float(mz))
    ppm_da = mz_f * float(ppm) * 1e-6 if ppm and ppm > 0 else 0.0
    da = float(mz_tolerance_da) if mz_tolerance_da and mz_tolerance_da > 0 else 0.0
    return max(da, ppm_da, 1e-12)


def _as_py(value: Any) -> Any:
    if value is None:
        return None
    if hasattr(value, "as_py"):
        try:
            return value.as_py()
        except Exception:
            pass
    if isinstance(value, np.generic):
        return value.item()
    return value


def _finite_1d(value: Any) -> np.ndarray:
    value = _as_py(value)
    if value is None:
        return np.zeros(0, dtype=float)
    if isinstance(value, float) and not math.isfinite(value):
        return np.zeros(0, dtype=float)
    if isinstance(value, str):
        text = value.strip()
        if not text or text.lower() in {"nan", "none", "null", "n/a"}:
            return np.zeros(0, dtype=float)
        parsed: Any
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            try:
                parsed = ast.literal_eval(text)
            except (SyntaxError, ValueError):
                return np.zeros(0, dtype=float)
        return _finite_1d(parsed)
    try:
        arr = np.asarray(value, dtype=float)
    except (TypeError, ValueError):
        return np.zeros(0, dtype=float)
    if arr.size == 0:
        return np.zeros(0, dtype=float)
    return np.ravel(arr).astype(float, copy=False)


def parse_peak_list(raw: Any) -> np.ndarray:
    """Parse (mz, intensity) pairs from MGF / JSON / column formats. Never raises."""
    raw = _as_py(raw)
    if raw is None:
        return _EMPTY.copy()
    if isinstance(raw, float) and not math.isfinite(raw):
        return _EMPTY.copy()
    if isinstance(raw, np.ndarray):
        if raw.size == 0:
            return _EMPTY.copy()
        if raw.ndim == 2 and raw.shape[1] >= 2:
            try:
                out = np.column_stack((raw[:, 0].astype(float), raw[:, 1].astype(float)))
            except (TypeError, ValueError):
                return _EMPTY.copy()
            return canonicalize_peaks(out)
        if raw.ndim == 1 and raw.dtype != object:
            mzs = raw.astype(float, copy=False)
            if mzs.size == 0:
                return _EMPTY.copy()
            ones = np.ones(mzs.shape[0], dtype=float)
            return canonicalize_peaks(np.column_stack((mzs, ones)))
        try:
            raw = raw.tolist()
        except Exception:
            return _EMPTY.copy()
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return _EMPTY.copy()
        if text[0] in "[{":
            try:
                return parse_peak_list(json.loads(text))
            except json.JSONDecodeError:
                try:
                    return parse_peak_list(ast.literal_eval(text))
                except (SyntaxError, ValueError):
                    pass
        pairs: list[list[float]] = []
        for line in text.replace(",", " ").splitlines():
            parts = line.split()
            if len(parts) < 2:
                continue
            try:
                pairs.append([float(parts[0]), float(parts[1])])
            except ValueError:
                continue
        if pairs:
            return canonicalize_peaks(np.asarray(pairs, dtype=float))
        return _EMPTY.copy()
    if isinstance(raw, dict):
        lower = {str(k).lower(): v for k, v in raw.items()}
        mzs = lower.get("mz") or lower.get("mzs") or lower.get("ms2_mzs")
        ints = (
            lower.get("intensity")
            or lower.get("intensities")
            or lower.get("ms2_normalized_intensities")
        )
        return peaks_from_parts(mzs=mzs, intensities=ints)
    if isinstance(raw, (list, tuple)):
        if not raw:
            return _EMPTY.copy()
        first = _as_py(raw[0])
        if isinstance(first, (list, tuple, np.ndarray)) and np.size(first) >= 2:
            pairs = []
            for item in raw:
                item = _as_py(item)
                try:
                    seq = list(item)
                    pairs.append([float(seq[0]), float(seq[1])])
                except (TypeError, ValueError, IndexError):
                    continue
            if not pairs:
                return _EMPTY.copy()
            return canonicalize_peaks(np.asarray(pairs, dtype=float))
        mzs = _finite_1d(raw)
        if mzs.size == 0:
            return _EMPTY.copy()
        return canonicalize_peaks(np.column_stack((mzs, np.ones(mzs.size, dtype=float))))
    return _EMPTY.copy()


def peaks_from_parts(
    peaks: Any = None,
    mzs: Any = None,
    intensities: Any = None,
) -> np.ndarray:
    """Competition-style parallel arrays, or a packed peaks cell."""
    mz_arr = _finite_1d(mzs) if mzs is not None else np.zeros(0, dtype=float)
    int_arr = _finite_1d(intensities) if intensities is not None else np.zeros(0, dtype=float)
    if mz_arr.size > 0:
        n = int(mz_arr.size)
        if int_arr.size == 0:
            int_arr = np.ones(n, dtype=float)
        else:
            n = min(n, int(int_arr.size))
            mz_arr = mz_arr[:n]
            int_arr = int_arr[:n]
        packed = canonicalize_peaks(np.column_stack((mz_arr, int_arr)))
        if packed.shape[0] > 0:
            return packed
    return parse_peak_list(peaks)


def canonicalize_peaks(peaks: Any) -> np.ndarray:
    """Finite mz>0, intensity>0 pairs, sorted by m/z. Empty (0, 2) on failure."""
    if isinstance(peaks, np.ndarray) and peaks.ndim == 2 and peaks.shape[1] >= 2:
        arr = np.column_stack((peaks[:, 0], peaks[:, 1])).astype(float, copy=False)
    else:
        parsed = parse_peak_list(peaks) if not isinstance(peaks, np.ndarray) else peaks
        if parsed.size == 0:
            return _EMPTY.copy()
        if parsed.ndim != 2 or parsed.shape[1] < 2:
            return _EMPTY.copy()
        arr = np.column_stack((parsed[:, 0], parsed[:, 1])).astype(float, copy=False)
    if arr.size == 0:
        return _EMPTY.copy()
    ok = np.isfinite(arr[:, 0]) & np.isfinite(arr[:, 1]) & (arr[:, 0] > 0) & (arr[:, 1] > 0)
    arr = arr[ok]
    if arr.shape[0] == 0:
        return _EMPTY.copy()
    order = np.argsort(arr[:, 0], kind="mergesort")
    return arr[order]


def prepare_peaks(
    peaks: Any,
    max_peaks: int = DEFAULT_MAX_PEAKS,
    min_rel_intensity: float = DEFAULT_MIN_REL_INTENSITY,
) -> np.ndarray:
    arr = canonicalize_peaks(peaks)
    if arr.shape[0] == 0:
        return _EMPTY.copy()
    if min_rel_intensity and min_rel_intensity > 0:
        base = float(np.max(arr[:, 1]))
        if base > 0:
            arr = arr[arr[:, 1] >= (min_rel_intensity * base)]
    if arr.shape[0] == 0:
        return _EMPTY.copy()
    cap = int(max_peaks) if max_peaks else arr.shape[0]
    if cap > 0 and arr.shape[0] > cap:
        keep = np.argpartition(arr[:, 1], -cap)[-cap:]
        arr = arr[keep]
        arr = arr[np.argsort(arr[:, 0], kind="mergesort")]
    return arr


def peaks_usable(peaks: Any, min_peaks: int = 1) -> bool:
    arr = peaks if isinstance(peaks, np.ndarray) else canonicalize_peaks(peaks)
    if arr is None or arr.size == 0:
        return False
    return int(arr.shape[0]) >= int(min_peaks)


def extract_peak_lists(
    n: int,
    peaks: Sequence[Any] | None = None,
    mzs: Sequence[Any] | None = None,
    intensities: Sequence[Any] | None = None,
) -> list[np.ndarray]:
    out: list[np.ndarray] = []
    for i in range(int(n)):
        p = peaks[i] if peaks is not None else None
        m = mzs[i] if mzs is not None else None
        inten = intensities[i] if intensities is not None else None
        out.append(canonicalize_peaks(peaks_from_parts(peaks=p, mzs=m, intensities=inten)))
    return out


def bin_peaks(peaks: Any, bin_width: float = 0.01) -> np.ndarray:
    """Sum intensities into fixed-width m/z bins (bin center as mz)."""
    arr = canonicalize_peaks(peaks)
    width = float(bin_width)
    if arr.shape[0] == 0 or width <= 0:
        return _EMPTY.copy()
    idx = np.floor(arr[:, 0] / width).astype(np.int64)
    bins: dict[int, float] = {}
    for bin_i, inten in zip(idx.tolist(), arr[:, 1].tolist()):
        bins[int(bin_i)] = bins.get(int(bin_i), 0.0) + float(inten)
    rows = np.array([[(k + 0.5) * width, v] for k, v in sorted(bins.items())], dtype=float)
    return rows


def _collect_pairs(
    query: np.ndarray,
    reference: np.ndarray,
    shift: float,
    mz_tolerance_da: float,
    ppm: float,
) -> list[tuple[float, int, int]]:
    pairs: list[tuple[float, int, int]] = []
    if query.shape[0] == 0 or reference.shape[0] == 0:
        return pairs
    q_mz = query[:, 0]
    r_mz = reference[:, 0] + float(shift)
    q_int = query[:, 1]
    r_int = reference[:, 1]
    for i in range(query.shape[0]):
        tol = match_tolerance_da(q_mz[i], mz_tolerance_da, ppm)
        for j in range(reference.shape[0]):
            if abs(float(q_mz[i]) - float(r_mz[j])) <= tol:
                pairs.append((float(q_int[i]) * float(r_int[j]), i, j))
    return pairs


def _greedy_assign(pairs: list[tuple[float, int, int]]) -> list[tuple[int, int]]:
    if not pairs:
        return []
    ordered = sorted(pairs, key=lambda t: t[0], reverse=True)
    used_q: set[int] = set()
    used_r: set[int] = set()
    matched: list[tuple[int, int]] = []
    for _, i, j in ordered:
        if i in used_q or j in used_r:
            continue
        used_q.add(i)
        used_r.add(j)
        matched.append((i, j))
    return matched


def _cosine_from_matches(query: np.ndarray, reference: np.ndarray, matched: list[tuple[int, int]]) -> float:
    if query.shape[0] == 0 or reference.shape[0] == 0:
        return 0.0
    norm_q = float(np.sqrt(np.sum(np.square(query[:, 1]))))
    norm_r = float(np.sqrt(np.sum(np.square(reference[:, 1]))))
    if norm_q <= 0.0 or norm_r <= 0.0:
        return 0.0
    num = 0.0
    for i, j in matched:
        num += float(query[i, 1]) * float(reference[j, 1])
    return float(max(0.0, min(1.0, num / (norm_q * norm_r))))


def intensity_cosine(
    query: Any,
    reference: Any,
    mz_tolerance_da: float = DEFAULT_MZ_TOLERANCE_DA,
    ppm: float = DEFAULT_PPM,
) -> float:
    q = prepare_peaks(query)
    r = prepare_peaks(reference)
    matched = _greedy_assign(_collect_pairs(q, r, shift=0.0, mz_tolerance_da=mz_tolerance_da, ppm=ppm))
    return _cosine_from_matches(q, r, matched)


def modified_cosine(
    query: Any,
    reference: Any,
    precursor_query: float | None,
    precursor_reference: float | None,
    mz_tolerance_da: float = DEFAULT_MZ_TOLERANCE_DA,
    ppm: float = DEFAULT_PPM,
) -> float:
    q = prepare_peaks(query)
    r = prepare_peaks(reference)
    shift = 0.0
    try:
        if precursor_query is not None and precursor_reference is not None:
            pq = float(precursor_query)
            pr = float(precursor_reference)
            if math.isfinite(pq) and math.isfinite(pr):
                shift = pq - pr
    except (TypeError, ValueError):
        shift = 0.0
    pairs = _collect_pairs(q, r, shift=0.0, mz_tolerance_da=mz_tolerance_da, ppm=ppm)
    if abs(shift) > 1e-9:
        pairs.extend(_collect_pairs(q, r, shift=shift, mz_tolerance_da=mz_tolerance_da, ppm=ppm))
    matched = _greedy_assign(pairs)
    return _cosine_from_matches(q, r, matched)


def _spectral_entropy(intensities: np.ndarray) -> float:
    vals = np.asarray(intensities, dtype=float)
    vals = vals[np.isfinite(vals) & (vals > 0)]
    if vals.size == 0:
        return 0.0
    total = float(vals.sum())
    if total <= 0:
        return 0.0
    p = vals / total
    return float(-np.sum(p * np.log(p)))


def entropy_similarity(
    query: Any,
    reference: Any,
    mz_tolerance_da: float = DEFAULT_MZ_TOLERANCE_DA,
    ppm: float = DEFAULT_PPM,
) -> float:
    """Unweighted entropy similarity (Li et al. 2021-style mix)."""
    q = prepare_peaks(query)
    r = prepare_peaks(reference)
    if q.shape[0] == 0 or r.shape[0] == 0:
        return 0.0
    matched = _greedy_assign(_collect_pairs(q, r, shift=0.0, mz_tolerance_da=mz_tolerance_da, ppm=ppm))
    used_q = {i for i, _ in matched}
    used_r = {j for _, j in matched}
    mixed: list[float] = [float(q[i, 1] + r[j, 1]) for i, j in matched]
    mixed.extend(float(q[i, 1]) for i in range(q.shape[0]) if i not in used_q)
    mixed.extend(float(r[j, 1]) for j in range(r.shape[0]) if j not in used_r)
    e_q = _spectral_entropy(q[:, 1])
    e_r = _spectral_entropy(r[:, 1])
    e_m = _spectral_entropy(np.asarray(mixed, dtype=float))
    sim = 1.0 - (2.0 * e_m - e_q - e_r) / math.log(4.0)
    if not math.isfinite(sim):
        return 0.0
    return float(max(0.0, min(1.0, sim)))


def binned_intensity_cosine(query: Any, reference: Any, bin_width: float = 0.01) -> float:
    bq = bin_peaks(query, bin_width=bin_width)
    br = bin_peaks(reference, bin_width=bin_width)
    if bq.shape[0] == 0 or br.shape[0] == 0:
        return 0.0
    by_q = {round(float(mz), 6): float(inten) for mz, inten in bq}
    by_r = {round(float(mz), 6): float(inten) for mz, inten in br}
    keys = set(by_q) | set(by_r)
    num = 0.0
    nq = 0.0
    nr = 0.0
    for key in keys:
        iq = by_q.get(key, 0.0)
        ir = by_r.get(key, 0.0)
        num += iq * ir
        nq += iq * iq
        nr += ir * ir
    den = math.sqrt(nq) * math.sqrt(nr)
    if den <= 0:
        return 0.0
    return float(max(0.0, min(1.0, num / den)))


def score_spectra(
    query: Any,
    reference: Any,
    precursor_query: float | None = None,
    precursor_reference: float | None = None,
    mz_tolerance_da: float = DEFAULT_MZ_TOLERANCE_DA,
    ppm: float = DEFAULT_PPM,
    bin_width: float = 0.01,
) -> SpectralScores:
    q = prepare_peaks(query)
    r = prepare_peaks(reference)
    if q.shape[0] == 0 or r.shape[0] == 0:
        return SpectralScores(cosine=0.0, modified_cosine=0.0, entropy=0.0, binned_cosine=0.0)
    return SpectralScores(
        cosine=intensity_cosine(q, r, mz_tolerance_da=mz_tolerance_da, ppm=ppm),
        modified_cosine=modified_cosine(
            q,
            r,
            precursor_query,
            precursor_reference,
            mz_tolerance_da=mz_tolerance_da,
            ppm=ppm,
        ),
        entropy=entropy_similarity(q, r, mz_tolerance_da=mz_tolerance_da, ppm=ppm),
        binned_cosine=binned_intensity_cosine(q, r, bin_width=bin_width),
    )
