"""Library-then-rank baseline. Never uses test labels.

Solid path: retrieve candidate SMILES from a labeled spectral library. When
the query has MS2 peaks, rank by a weighted fusion of formula agreement,
modified-cosine, fingerprint Tanimoto, and precursor delta. Lex mode keeps
the older (formula, MS2, delta) sort. Without peaks, fall back to precursor
+ formula.

Fit on a train table (builds a precursor m/z + adduct index once; peak
arrays stored once). Predict one 25-list per test `molecule_id` (aggregating
multiple spectra). Query SMILES / InChIKey columns are ignored.

High-precision **exact MS2** library hits (modified cosine ≥ identity
threshold) stay first. Remaining slots are fused (spectral sim, formula
agree, fingerprint Tanimoto, precursor-delta) and filled by CSI:FingerID-lite
(`legacy.denovo.fill_slots` on the lex path): consensus Morgan/MACCS of indexed
neighbors, then Tanimoto over formula-matched library SMILES, a looser mz
window, and optional extras plus a formula-isomer structure index (ChEBI
slice; no PubChem).
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Sequence

import numpy as np
import pandas as pd

from legacy.denovo import fill_slots
from legacy.fingerprint_rank import (
    consensus_fingerprint,
    fingerprint_vector,
    gather_candidates,
    tanimoto,
    top_neighbor_smiles,
)
from legacy.formula import formula_from_smiles, formulas_from_precursor, normalize_adduct
from src.io_utils import discover_columns, drop_label_columns, load_config
from legacy.library_index import LibraryIndex, build_library_index
from src.metric import smiles_to_inchikey14
from legacy.ranking_fusion import (
    CandidateScore,
    normalize_weights,
    rank_fused,
)
from legacy.spectrum_sim import (
    extract_peak_lists,
    modified_cosine,
    peaks_usable,
)
from legacy.structure_index import StructureIndex

K_DEFAULT = 25
PAD_SMILES = "C"  # methane; valid SMILES used only to fill a 25-list
PAD_BANK = ("C", "CC", "CCC", "CCCC", "CCCCC", "N", "O", "C=C", "C#C", "CI")
DEFAULT_WINDOW_DA = 0.5
DEFAULT_N_NEIGHBORS = 64


def _valid_unique(smiles_list: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for smi in smiles_list:
        if not smi or not str(smi).strip():
            continue
        text = str(smi).strip()
        key = smiles_to_inchikey14(text) or f"raw::{text}"
        if key in seen:
            continue
        seen.add(key)
        out.append(text)
    return out


def frequency_rank(train_smiles: list[str], k: int = K_DEFAULT) -> list[str]:
    counts = Counter(s for s in train_smiles if s and str(s).strip())
    # InChIKey canonicalization is the slow step. Only the top of the
    # frequency list is used as padding, so do not parse the whole library.
    ranked = [s for s, _ in counts.most_common(max(k * 8, k))]
    ranked = _valid_unique(ranked)
    return pad_list(ranked, k)


def pad_list(smiles: list[str], k: int = K_DEFAULT) -> list[str]:
    out = _valid_unique(smiles)[:k]
    if len(out) < k:
        for smi in PAD_BANK:
            if len(out) >= k:
                break
            extra = _valid_unique(out + [smi])
            if extra and extra[-1] not in out:
                out.append(extra[-1])
        while len(out) < k:
            # Last resort: still fill length, duplicates will be skipped by the metric.
            out.append(PAD_SMILES)
    return out[:k]


def nearest_mass_rank(
    query_mz: float,
    library: pd.DataFrame,
    smiles_col: str,
    mz_col: str,
    k: int = K_DEFAULT,
    n_neighbors: int = DEFAULT_N_NEIGHBORS,
    adduct: str | None = None,
    adduct_col: str | None = None,
) -> list[str]:
    mz = pd.to_numeric(library[mz_col], errors="coerce")
    cols = [smiles_col, mz_col]
    if adduct_col and adduct_col in library.columns and adduct_col not in cols:
        cols.append(adduct_col)
    valid = library.loc[mz.notna(), cols].copy()
    if valid.empty or query_mz is None or (isinstance(query_mz, float) and np.isnan(query_mz)):
        return frequency_rank(library[smiles_col].astype(str).tolist(), k=k)
    delta = (pd.to_numeric(valid[mz_col], errors="coerce") - float(query_mz)).abs()
    valid = valid.assign(_delta=delta)
    if adduct_col and adduct_col in valid.columns and adduct:
        valid = valid.assign(_adduct_miss=valid[adduct_col].astype(str) != str(adduct))
    else:
        valid = valid.assign(_adduct_miss=1)
    valid = valid.sort_values(["_delta", "_adduct_miss", smiles_col])
    neighbors = valid.head(n_neighbors)
    freq = Counter(neighbors[smiles_col].astype(str).tolist())
    ordered = sorted(
        freq.items(),
        key=lambda kv: (
            neighbors.loc[neighbors[smiles_col].astype(str) == kv[0], "_delta"].min(),
            neighbors.loc[neighbors[smiles_col].astype(str) == kv[0], "_adduct_miss"].min(),
            -kv[1],
            kv[0],
        ),
    )
    ranked = [s for s, _ in ordered]
    ranked.extend(frequency_rank(library[smiles_col].astype(str).tolist(), k=k))
    return pad_list(ranked, k)


def format_cell(smiles: list[str], k: int = K_DEFAULT) -> str:
    return ";".join(pad_list(smiles, k=k))


def peak_lists_from_df(df: pd.DataFrame, cols: dict[str, str | None] | None = None) -> list[Any]:
    """Pull packed `peaks` and/or `ms2_mzs` + intensity columns. Empty if absent."""
    mapping = cols if cols is not None else discover_columns(df)
    n = len(df)
    peaks_col = mapping.get("peaks")
    mz_col = mapping.get("ms2_mzs")
    int_col = mapping.get("ms2_intensities")
    peaks_seq = df[peaks_col].tolist() if peaks_col and peaks_col in df.columns else None
    mz_seq = df[mz_col].tolist() if mz_col and mz_col in df.columns else None
    int_seq = df[int_col].tolist() if int_col and int_col in df.columns else None
    if peaks_seq is None and mz_seq is None:
        return extract_peak_lists(n)
    return extract_peak_lists(n, peaks=peaks_seq, mzs=mz_seq, intensities=int_seq)


class LibraryRanker:
    """Fit on train (labels + precursor m/z); predict 25 SMILES per molecule_id.

    `fit` builds `legacy.library_index.LibraryIndex` **once** (Da buckets + adduct
    buckets). Peak lists live only on that index. `predict` MS2-ranks the
    per-query shortlist, not the full library.
    """

    def __init__(
        self,
        k: int = K_DEFAULT,
        window_da: float = DEFAULT_WINDOW_DA,
        n_neighbors: int = DEFAULT_N_NEIGHBORS,
        config: dict[str, Any] | None = None,
        extra_smiles: Sequence[str] | None = None,
        structure_index: StructureIndex | None = None,
    ) -> None:
        self.k = int(k)
        self.window_da = float(window_da)
        self.n_neighbors = int(n_neighbors)
        self.config = config if config is not None else load_config()
        self.smiles_col: str | None = None
        self.mz_col: str | None = None
        self.adduct_col: str | None = None
        self.id_col: str | None = None
        self.key_col: str | None = None
        self.formula_col: str | None = None
        self.peaks_col: str | None = None
        self.ms2_mz_col: str | None = None
        self.ms2_int_col: str | None = None
        self.index: LibraryIndex | None = None
        self._freq_rank: list[str] = []
        self.fitted_ = False
        self.last_n_candidates: int = 0
        self.last_query_formulas: set[str] = set()
        fcfg = (self.config or {}).get("formula") or {}
        self.use_formula = bool(fcfg.get("enabled", True))
        self.formula_ppm = float(fcfg.get("ppm", 10.0))
        self.formula_max = int(fcfg.get("max_results", 15))
        scfg = (self.config or {}).get("spectrum") or {}
        self.use_spectrum = bool(scfg.get("enabled", True))
        self.spec_da = float(scfg.get("mz_tolerance_da", 0.05))
        self.spec_ppm = float(scfg.get("ppm", 20.0))
        self.spec_min_peaks = int(scfg.get("min_peaks", 1))
        self.spec_aggregate = str(scfg.get("aggregate", "max")).strip().lower()
        icfg = (self.config or {}).get("library_index") or {}
        if window_da == DEFAULT_WINDOW_DA and "window_da" in icfg:
            self.window_da = float(icfg["window_da"])
        self.window_ppm = float(icfg.get("window_ppm", scfg.get("ppm", 20.0)))
        self.bucket_da = float(icfg.get("bucket_da", 1.0))
        self.max_candidates = int(icfg.get("max_candidates", 256))
        if n_neighbors == DEFAULT_N_NEIGHBORS and "n_neighbors" in icfg:
            self.n_neighbors = int(icfg["n_neighbors"])
        self.prefer_adduct = bool(icfg.get("prefer_adduct", True))
        fpcfg = (self.config or {}).get("fingerprint") or {}
        self.use_fingerprint = bool(fpcfg.get("enabled", True))
        self.ms2_identity_min = float(fpcfg.get("ms2_identity_min", 0.85))
        self.fp_n_neighbors = int(fpcfg.get("n_neighbors", 16))
        self.fp_min_neighbor_sim = float(fpcfg.get("min_neighbor_sim", 0.05))
        self.fp_method = str(fpcfg.get("method", "average")).strip().lower()
        self.loose_window_da = float(fpcfg.get("loose_window_da", 2.0))
        self.loose_window_ppm = float(fpcfg.get("loose_window_ppm", 50.0))
        # 0 = keep every structure-index / extra isomer (child-010 flood mode).
        # >0 keeps only the top-N new fills by Tanimoto after scoring.
        self.max_structure_fill = int(fpcfg.get("max_structure_fill", 0) or 0)
        self.extra_smiles = [str(s).strip() for s in (extra_smiles or []) if s and str(s).strip()]
        self.structure_index = structure_index
        self.last_best_ms2 = 0.0
        self.last_fingerprint_fill = False
        self.last_n_fp_candidates = 0
        rcfg = (self.config or {}).get("ranking") or {}
        mode = str(rcfg.get("mode", "fusion")).strip().lower()
        self.rank_mode = mode if mode in {"fusion", "lex"} else "fusion"
        self.fusion_weights = normalize_weights(rcfg.get("fusion"))
        self.identity_first = bool(rcfg.get("identity_first", True))
        self._last_neighbor_pairs: list[tuple[str, float]] = []

    def fit(self, train: pd.DataFrame) -> "LibraryRanker":
        cols = discover_columns(train, self.config)
        self.id_col = cols.get("id")
        self.smiles_col = cols.get("smiles")
        self.mz_col = cols.get("precursor_mz")
        self.adduct_col = cols.get("adduct")
        self.key_col = cols.get("inchikey14")
        self.formula_col = cols.get("formula")
        self.peaks_col = cols.get("peaks")
        self.ms2_mz_col = cols.get("ms2_mzs")
        self.ms2_int_col = cols.get("ms2_intensities")
        if self.smiles_col is None or self.smiles_col not in train.columns:
            raise ValueError(
                f"library fit needs a SMILES column; discovered={cols}. "
                "Inspect real headers; do not guess."
            )
        work = train.dropna(subset=[self.smiles_col]).copy()
        work = work[work[self.smiles_col].astype(str).str.strip() != ""]
        if work.empty:
            raise ValueError("library train table has no non-empty SMILES")
        smiles = work[self.smiles_col].astype(str).tolist()
        print(f"library_fit n={len(work)} freq_rank_start", flush=True)
        self._freq_rank = frequency_rank(smiles, k=self.k)
        print("library_fit freq_rank_done index_start", flush=True)
        # Peak arrays live only on the index (not a second copy on a retained frame).
        self.index = build_library_index(
            work,
            config=self.config,
            window_da=self.window_da,
            window_ppm=self.window_ppm,
            bucket_da=self.bucket_da,
            max_candidates=self.max_candidates,
            n_neighbors=self.n_neighbors,
            prefer_adduct=self.prefer_adduct,
            cols=cols,
        )
        del work
        self.fitted_ = True
        print(f"library_fit index_done n={len(self.index or [])}", flush=True)
        return self

    def _query_formula_set(self, query_mzs: list[float], query_adducts: list[str]) -> set[str]:
        if not self.use_formula:
            self.last_query_formulas = set()
            return set()
        out: set[str] = set()
        for qmz, qadd in zip(query_mzs, query_adducts):
            if qmz is None or (isinstance(qmz, float) and np.isnan(qmz)):
                continue
            if not qadd:
                continue
            for hit in formulas_from_precursor(
                float(qmz), qadd, ppm=self.formula_ppm, max_results=self.formula_max
            ):
                out.add(hit.formula)
        self.last_query_formulas = out
        return out

    def _blocked_keys(self, exclude_inchikey14: str | None) -> set[str]:
        key = str(exclude_inchikey14).strip() if exclude_inchikey14 else ""
        return {key} if key else set()

    def _is_blocked(self, smi: str, blocked: set[str]) -> bool:
        if not blocked:
            return False
        key = smiles_to_inchikey14(smi) or f"raw::{smi}"
        return key in blocked

    def _freq_for_query(self, blocked: set[str]) -> list[str]:
        if not blocked:
            return list(self._freq_rank)
        return [s for s in self._freq_rank if not self._is_blocked(s, blocked)]

    def _formula_agree_smiles(self, smi: str, query_formulas: set[str]) -> float:
        if not query_formulas:
            return 0.0
        form = formula_from_smiles(smi)
        return 1.0 if form and form in query_formulas else 0.0

    def collect_candidate_scores(
        self,
        query_mzs: list[float],
        query_adducts: list[str],
        query_peaks: list[Any] | None = None,
        *,
        exclude_inchikey14: str | None = None,
    ) -> list[CandidateScore]:
        """Library shortlist + isomer extras with the four fusion features.

        ``exclude_inchikey14`` drops that compound from the *spectral* library
        (and from frequency padding). Structure-index extras are kept.
        """
        index = self.index
        blocked = self._blocked_keys(exclude_inchikey14)
        self.last_best_ms2 = 0.0
        self.last_fingerprint_fill = False
        self.last_n_fp_candidates = 0
        self._last_neighbor_pairs: list[tuple[str, float]] = []
        query_formulas = self._query_formula_set(query_mzs, query_adducts)
        if index is None or len(index) == 0:
            self.last_n_candidates = 0
            return self._scores_from_extras(
                [],
                [],
                query_formulas,
                query_mzs,
                query_adducts,
                blocked,
            )

        best, neighbor_pairs, n_scanned = self._scan_library(
            index, query_mzs, query_adducts, query_peaks, blocked, query_formulas
        )
        self.last_n_candidates = n_scanned
        self._last_neighbor_pairs = neighbor_pairs
        if neighbor_pairs:
            self.last_best_ms2 = max(sim for _, sim in neighbor_pairs)
        elif best:
            self.last_best_ms2 = max(rec[1] for rec in best.values())

        scores: list[CandidateScore] = []
        for smi, rec in best.items():
            formula_miss, sim_max, sim_sum, sim_n, delta, _adduct_miss = rec
            sim = (sim_sum / sim_n) if (self.spec_aggregate == "mean" and sim_n) else sim_max
            scores.append(
                CandidateScore(
                    smiles=smi,
                    spectral=float(sim),
                    formula_agree=0.0 if formula_miss else 1.0,
                    fingerprint=0.0,
                    delta=float(delta),
                    identity=float(sim) >= self.ms2_identity_min,
                )
            )
        return self._scores_from_extras(
            scores,
            neighbor_pairs,
            query_formulas,
            query_mzs,
            query_adducts,
            blocked,
        )

    def _scan_library(
        self,
        index: LibraryIndex,
        query_mzs: list[float],
        query_adducts: list[str],
        query_peaks: list[Any] | None,
        blocked: set[str],
        query_formulas: set[str],
    ) -> tuple[dict[str, tuple[int, float, float, int, float, int]], list[tuple[str, float]], int]:
        best: dict[str, tuple[int, float, float, int, float, int]] = {}
        neighbor_pairs: list[tuple[str, float]] = []
        have_lib_formulas = index.formula is not None and len(index.formula) == len(index)
        have_lib_peaks = index.peaks is not None and len(index.peaks) == len(index)
        use_spec = bool(self.use_spectrum and have_lib_peaks)
        q_peaks = query_peaks or []
        use_mean = self.spec_aggregate == "mean"
        n_scanned = 0

        for qi, (qmz, qadd) in enumerate(zip(query_mzs, query_adducts)):
            if qmz is None or (isinstance(qmz, float) and np.isnan(qmz)):
                continue
            qmz_f = float(qmz)
            qpk = q_peaks[qi] if qi < len(q_peaks) else None
            q_has_peaks = use_spec and peaks_usable(qpk, self.spec_min_peaks)
            cand = index.query_indices(
                qmz_f,
                qadd,
                window_da=self.window_da,
                window_ppm=self.window_ppm,
            )
            n_scanned += int(cand.size)
            qadd_c = normalize_adduct(qadd) or (str(qadd).strip() if qadd else "")
            for i in cand.tolist():
                smi = str(index.smiles[i])
                if self._is_blocked(smi, blocked):
                    continue
                delta = abs(float(index.mz[i]) - qmz_f)
                adduct_miss = 0 if (qadd_c and str(index.adduct[i]) == qadd_c) else 1
                if query_formulas and have_lib_formulas:
                    lib_f = str(index.formula[i]).strip()
                    if not lib_f or lib_f.lower() in {"nan", "none", "n/a", "na"}:
                        formula_miss = 0
                    else:
                        formula_miss = 0 if lib_f in query_formulas else 1
                else:
                    formula_miss = 0
                sim = 0.0
                if q_has_peaks and have_lib_peaks:
                    lib_pk = index.peaks[i]
                    if peaks_usable(lib_pk, self.spec_min_peaks):
                        sim = float(
                            modified_cosine(
                                qpk,
                                lib_pk,
                                qmz_f,
                                float(index.mz[i]),
                                mz_tolerance_da=self.spec_da,
                                ppm=self.spec_ppm,
                            )
                        )
                if sim > 0.0:
                    neighbor_pairs.append((smi, sim))
                prev = best.get(smi)
                if prev is None:
                    best[smi] = (formula_miss, sim, sim, 1, delta, adduct_miss)
                    continue
                p_f, p_max, p_sum, p_n, p_d, p_a = prev
                if use_mean:
                    best[smi] = (
                        min(p_f, formula_miss),
                        max(p_max, sim),
                        p_sum + sim,
                        p_n + 1,
                        min(p_d, delta),
                        min(p_a, adduct_miss),
                    )
                else:
                    cand_lex = (formula_miss, -sim, delta, adduct_miss)
                    prev_lex = (p_f, -p_max, p_d, p_a)
                    if cand_lex < prev_lex:
                        best[smi] = (formula_miss, sim, p_sum + sim, p_n + 1, delta, adduct_miss)
        return best, neighbor_pairs, n_scanned

    def _scores_from_extras(
        self,
        scores: list[CandidateScore],
        neighbor_pairs: list[tuple[str, float]],
        query_formulas: set[str],
        query_mzs: list[float],
        query_adducts: list[str],
        blocked: set[str],
    ) -> list[CandidateScore]:
        if not self.use_fingerprint:
            return scores
        neigh_smi, neigh_w = top_neighbor_smiles(
            neighbor_pairs,
            n_neighbors=self.fp_n_neighbors,
            min_sim=self.fp_min_neighbor_sim,
        )
        query_fp = consensus_fingerprint(neigh_smi, neigh_w, method=self.fp_method)
        extras = gather_candidates(
            index=self.index,
            query_formulas=query_formulas,
            query_mzs=query_mzs,
            query_adducts=query_adducts,
            extra_smiles=self.extra_smiles,
            structure_index=self.structure_index,
            loose_window_da=self.loose_window_da,
            loose_window_ppm=self.loose_window_ppm,
            exclude_keys=blocked,
        )
        lib_keys = {
            (smiles_to_inchikey14(c.smiles) or f"raw::{c.smiles}") for c in scores
        }
        by_key = {
            (smiles_to_inchikey14(c.smiles) or f"raw::{c.smiles}"): c for c in scores
        }
        for smi in extras:
            text = str(smi).strip()
            if not text:
                continue
            key = smiles_to_inchikey14(text) or f"raw::{text}"
            fp = tanimoto(query_fp, fingerprint_vector(text)) if query_fp is not None else 0.0
            prev = by_key.get(key)
            if prev is None:
                by_key[key] = CandidateScore(
                    smiles=text,
                    spectral=0.0,
                    formula_agree=self._formula_agree_smiles(text, query_formulas),
                    fingerprint=float(fp),
                    delta=float("inf"),
                    identity=False,
                )
            else:
                prev.fingerprint = max(prev.fingerprint, float(fp))
        if query_fp is not None:
            for rec in by_key.values():
                if rec.fingerprint <= 0.0:
                    rec.fingerprint = float(
                        tanimoto(query_fp, fingerprint_vector(rec.smiles))
                    )
        lib_recs = [by_key[k] for k in lib_keys if k in by_key]
        structure_new = [rec for k, rec in by_key.items() if k not in lib_keys]
        cap = int(self.max_structure_fill or 0)
        if cap > 0 and len(structure_new) > cap:
            structure_new.sort(
                key=lambda c: (-float(c.fingerprint), str(c.smiles))
            )
            structure_new = structure_new[:cap]
        out = lib_recs + structure_new
        self.last_fingerprint_fill = True
        self.last_n_fp_candidates = len(out)
        return out

    def rank_one(
        self,
        *,
        precursor_mz: float,
        adduct: str,
        peaks: Any = None,
        exclude_inchikey14: str | None = None,
        weights: dict[str, float] | None = None,
        mode: str | None = None,
    ) -> list[str]:
        """Rank a single query. Used by leave-InChIKey14-out sweeps."""
        return self._rank_from_queries(
            [float(precursor_mz)],
            [str(adduct) if adduct is not None else ""],
            [peaks],
            exclude_inchikey14=exclude_inchikey14,
            weights=weights,
            mode=mode,
        )

    def _rank_from_queries(
        self,
        query_mzs: list[float],
        query_adducts: list[str],
        query_peaks: list[Any] | None = None,
        exclude_inchikey14: str | None = None,
        weights: dict[str, float] | None = None,
        mode: str | None = None,
    ) -> list[str]:
        blocked = self._blocked_keys(exclude_inchikey14)
        freq = self._freq_for_query(blocked)
        scores = self.collect_candidate_scores(
            query_mzs,
            query_adducts,
            query_peaks,
            exclude_inchikey14=exclude_inchikey14,
        )
        rank_mode = (mode or self.rank_mode or "fusion").strip().lower()
        fusion_w = normalize_weights(weights if weights is not None else self.fusion_weights)
        if not scores:
            return pad_list(list(freq), self.k)

        if rank_mode == "lex":
            ranked = self._rank_lex(scores, query_mzs, query_adducts, blocked)
        else:
            ranked = rank_fused(
                scores,
                k=self.k,
                weights=fusion_w,
                window_da=self.window_da,
                identity_first=self.identity_first,
                mode="fusion",
            )
        if not ranked:
            ranked = list(freq)
        ranked.extend(freq)
        return pad_list(ranked, self.k)

    def _rank_lex(
        self,
        scores: list[CandidateScore],
        query_mzs: list[float],
        query_adducts: list[str],
        blocked: set[str],
    ) -> list[str]:
        """Previous (formula, MS2, delta) sort plus fingerprint fill."""
        identity = [c for c in scores if c.identity]
        identity.sort(key=lambda c: (-c.formula_agree, -c.spectral, c.delta, c.smiles))
        prefix = [c.smiles for c in identity]
        if not self.use_fingerprint:
            rest = [c for c in scores if not c.identity]
            rest.sort(key=lambda c: (-c.formula_agree, -c.spectral, c.delta, c.smiles))
            return prefix + [c.smiles for c in rest]
        neighbor_pairs = list(getattr(self, "_last_neighbor_pairs", []))
        neigh_smi, neigh_w = top_neighbor_smiles(
            neighbor_pairs,
            n_neighbors=self.fp_n_neighbors,
            min_sim=self.fp_min_neighbor_sim,
        )
        weak = self.last_best_ms2 < self.ms2_identity_min
        if weak or len(prefix) < self.k:
            filled = fill_slots(
                prefix,
                "",
                k=self.k,
                extra_smiles=self.extra_smiles,
                structure_index=self.structure_index,
                index=self.index,
                query_formulas=self._query_formula_set(query_mzs, query_adducts),
                query_mzs=query_mzs,
                query_adducts=query_adducts,
                loose_window_da=self.loose_window_da,
                loose_window_ppm=self.loose_window_ppm,
                neighbor_smiles=neigh_smi,
                neighbor_weights=neigh_w,
                exclude_keys=blocked,
            )
            self.last_fingerprint_fill = True
            self.last_n_fp_candidates = len(filled)
            return list(filled)
        return list(prefix)

    def predict(self, queries: pd.DataFrame) -> pd.DataFrame:
        if not self.fitted_:
            raise RuntimeError("LibraryRanker.fit(...) before predict")
        # Keep the query id even when it is inchikey14 (real-train OOF); that
        # column is also a label token and would otherwise be stripped.
        pre = discover_columns(queries, self.config)
        keep_id = pre.get("id")
        q = drop_label_columns(queries, id_col=keep_id)
        qcols = discover_columns(q, self.config)
        id_col = qcols.get("id") or keep_id or (q.columns[0] if len(q.columns) else None)
        if id_col is None or id_col not in q.columns:
            raise ValueError("queries need an id column (molecule_id)")
        mz_col = qcols.get("precursor_mz")
        adduct_col = qcols.get("adduct")
        rows: list[dict[str, str]] = []
        grouped = q.groupby(q[id_col].astype(str), sort=False)
        use_mass = (
            self.index is not None
            and len(self.index) > 0
            and mz_col is not None
            and mz_col in q.columns
        )
        for mol_id, grp in grouped:
            if use_mass:
                mzs = pd.to_numeric(grp[mz_col], errors="coerce").tolist()
                if adduct_col and adduct_col in grp.columns:
                    adds = grp[adduct_col].astype(str).tolist()
                else:
                    adds = [""] * len(mzs)
                try:
                    q_peaks = peak_lists_from_df(grp, qcols)
                except Exception:
                    q_peaks = extract_peak_lists(len(mzs))
                ranked = self._rank_from_queries(
                    [float(x) if pd.notna(x) else float("nan") for x in mzs],
                    adds,
                    q_peaks,
                )
            else:
                ranked = list(self._freq_rank)
            rows.append({str(id_col): str(mol_id), "smiles": format_cell(ranked, k=self.k)})
        return pd.DataFrame(rows)


def rank_queries(
    queries: pd.DataFrame,
    library: pd.DataFrame | None,
    query_id_col: str,
    library_smiles_col: str | None,
    query_mz_col: str | None = None,
    library_mz_col: str | None = None,
    k: int = K_DEFAULT,
) -> pd.DataFrame:
    """Build a 25-list per query molecule id. Ignores any SMILES column on `queries`."""
    if library is None or library_smiles_col is None or library.empty:
        ids = queries[query_id_col].astype(str).drop_duplicates().tolist()
        cell = format_cell([PAD_SMILES], k=k)
        return pd.DataFrame({query_id_col: ids, "smiles": [cell] * len(ids)})

    ranker = LibraryRanker(k=k)
    # Ensure discover_columns can see the provided names even if config differs.
    lib = library.copy()
    if library_smiles_col not in lib.columns:
        raise ValueError(f"library missing {library_smiles_col}")
    ranker.fit(lib)
    q = queries.copy()
    if query_id_col not in q.columns:
        raise ValueError(f"queries missing {query_id_col}")
    # If caller passed explicit mz names, keep them; LibraryRanker discovers.
    _ = query_mz_col, library_mz_col
    out = ranker.predict(q)
    if query_id_col not in out.columns and out.columns[0] != query_id_col:
        out = out.rename(columns={out.columns[0]: query_id_col})
    return out
