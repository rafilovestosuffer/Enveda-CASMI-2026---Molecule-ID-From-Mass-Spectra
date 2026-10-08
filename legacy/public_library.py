"""Public spectral-library ingest (GNPS / MassBank-shaped tables).

Competition train/test parquet is **not** read here. Sources must be freely
public and equally accessible. See ``reports/external_data.md``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Iterable, Iterator

import pandas as pd

from legacy.formula import normalize_adduct
from src.io_utils import (
    KAGGLE_INPUT,
    discover_columns,
    read_ranking_table,
    read_table,
)
from legacy.spectrum_sim import extract_peak_lists, peaks_from_parts

ROOT = Path(__file__).resolve().parents[1]
EXTERNAL_DIR = ROOT / "data" / "external"
FIXTURE_DIR = ROOT / "tests" / "fixtures" / "public_library"

# Native GNPS libraries default to CC0 (GNPS docs). IMPORT libraries are skipped
# unless the caller passes an explicit path.
DEFAULT_GNPS_LIBRARY = "MMV_POSITIVE"
GNPS_MGF_URL = "https://external.gnps2.org/gnpslibrary/{library}.mgf"
GNPS_JSON_URL = "https://external.gnps2.org/gnpslibrary/{library}.json"
GNPS_CATALOG_URL = "https://external.gnps2.org/gnpslibrary.json"
GNPS_DOCS_URL = "https://ccms-ucsd.github.io/GNPSDocumentation/downloadlibraries/"

# Native GNPS slices small enough for the 15–20 minute loop. Not IMPORT.
# GNPS-LIBRARY (~142 MB) and ALL_GNPS (millions) are opt-in later, not default.
DEFAULT_GNPS_SLICES = (
    "MMV_POSITIVE",
    "MMV_NEGATIVE",
    "GNPS-NIH-CLINICALCOLLECTION1",
    "GNPS-NIH-CLINICALCOLLECTION2",
    "GNPS-COLLECTIONS-PESTICIDES-POSITIVE",
    "GNPS-COLLECTIONS-PESTICIDES-NEGATIVE",
    "BILELIB19",
    "GNPS-FAULKNERLEGACY",
    "GNPS-NIH-SMALLMOLECULEPHARMACOLOGICALLYACTIVE",
    "GNPS-COLLECTIONS-MISC",
)
# Fallback if the first slices stay well under 1k spectra (still type=GNPS).
EXTRA_GNPS_SLICES = (
    "GNPS-MSMLS",
    "PSU-MSMLS",
    "LDB_POSITIVE",
    "LDB_NEGATIVE",
    "GNPS-NIH-NATURALPRODUCTSLIBRARY",
)
ALLOWED_GNPS_CATALOG_TYPES = frozenset({"GNPS"})
# Full dumps stay out of the default slice list. GNPS-LIBRARY is opt-in only
# when explicitly named via --library / --libraries (still not ALL_GNPS / NIST).
OPT_IN_GNPS_LIBRARIES = frozenset({"GNPS-LIBRARY"})
SKIP_GNPS_LIBRARIES = frozenset(
    {
        "ALL_GNPS",
        "GNPS-NIST14-MATCHES",
    }
)

LIBRARY_TABLE_COLUMNS = (
    "smiles",
    "precursor_mz",
    "adduct",
    "molecule_id",
    "spectrum_id",
    "compound_name",
    "peaks",
    "source",
    "molecular_formula",
)

_SKIP_NAME_PARTS = (
    "sample_submission",
    "train.parquet",
    "test.parquet",
    "train.csv",
    "test.csv",
    "formula_isomers",
    "structure_source",
)
_ADDUCT_IN_TEXT = re.compile(
    r"\[M[^\]]*\][+-]?|M\+NH4|M\+Na|M\+NA|M\+K|M\+H|M-H|M\+Cl|M\+CL",
    re.IGNORECASE,
)
_EMPTY = {"", "n/a", "na", "none", "nan", "null"}


def catalog_library_allowed(
    item: dict[str, Any] | str,
    *,
    library: str = "",
    allow_opt_in: bool = False,
) -> bool:
    """True for native GNPS catalog rows; False for IMPORT / NIST / ALL_GNPS.

    ``GNPS-LIBRARY`` is allowed only when ``allow_opt_in=True`` (explicit request).
    """
    if isinstance(item, str):
        name = item.strip()
        kind = "GNPS"
    else:
        name = str(item.get("library") or library or "").strip()
        kind = str(item.get("type") or "GNPS").strip().upper()
    if not name:
        return False
    upper = name.upper()
    if upper in {s.upper() for s in SKIP_GNPS_LIBRARIES}:
        return False
    if upper in {s.upper() for s in OPT_IN_GNPS_LIBRARIES} and not allow_opt_in:
        return False
    if "NIST" in upper:
        return False
    if kind not in ALLOWED_GNPS_CATALOG_TYPES:
        return False
    return True


def select_catalog_libraries(
    catalog: list[Any] | None,
    *,
    requested: list[str] | None = None,
    max_libraries: int | None = None,
    include_extra: bool = True,
) -> list[str]:
    """Pick a few small type=GNPS slices. Never NIST, IMPORT, or ALL_GNPS."""
    allowed_names: set[str] = set()
    if catalog:
        for item in catalog:
            if isinstance(item, dict) and catalog_library_allowed(item):
                allowed_names.add(str(item.get("library")))
            elif isinstance(item, str) and catalog_library_allowed(item):
                allowed_names.add(item)
    by_name: dict[str, Any] = {}
    if catalog:
        for item in catalog:
            if isinstance(item, dict):
                key = str(item.get("library") or "").strip()
                if key:
                    by_name[key] = item
            elif isinstance(item, str) and item.strip():
                by_name[item.strip()] = item
    # Explicit opt-in (e.g. GNPS-LIBRARY) joins the allow-set only when the
    # catalog type is still GNPS / the name is known-safe without a catalog row.
    if requested:
        for name in requested:
            text = str(name).strip()
            item = by_name.get(text, text)
            if catalog_library_allowed(item, allow_opt_in=True):
                allowed_names.add(text)
    ordered: list[str] = []
    seen: set[str] = set()

    def _add(name: str, *, allow_opt_in: bool = False) -> None:
        text = str(name).strip()
        if not text or text in seen:
            return
        item = by_name.get(text, text)
        if not catalog_library_allowed(item, allow_opt_in=allow_opt_in):
            return
        if allowed_names and text not in allowed_names:
            return
        seen.add(text)
        ordered.append(text)

    if requested:
        for name in requested:
            _add(name, allow_opt_in=True)
    else:
        for name in DEFAULT_GNPS_SLICES:
            _add(name)
        if include_extra:
            for name in EXTRA_GNPS_SLICES:
                _add(name)
    if max_libraries is not None:
        return ordered[: int(max_libraries)]
    return ordered


def merge_library_frames(frames: Iterable[pd.DataFrame]) -> pd.DataFrame:
    """Stack public-library tables. Keep multiple CE; drop duplicate spectrum ids."""
    parts = [df for df in frames if df is not None and not getattr(df, "empty", True)]
    if not parts:
        return pd.DataFrame(columns=list(LIBRARY_TABLE_COLUMNS))
    out = pd.concat(parts, ignore_index=True)
    for col in LIBRARY_TABLE_COLUMNS:
        if col not in out.columns:
            out[col] = None
    if "spectrum_id" in out.columns:
        sid = out["spectrum_id"].astype(str).str.strip()
        empty = sid.eq("") | sid.str.lower().isin(_EMPTY)
        marked = out.copy()
        marked["_sid"] = sid
        keep_empty = marked.loc[empty]
        keep_ids = marked.loc[~empty].drop_duplicates(subset=["_sid"], keep="first")
        out = pd.concat([keep_ids, keep_empty], ignore_index=True)
        out = out.drop(columns=["_sid"], errors="ignore")
    return out.loc[:, list(LIBRARY_TABLE_COLUMNS)]


def _clean(value: Any) -> str:
    if value is None or (isinstance(value, float) and value != value):
        return ""
    return str(value).strip()


def infer_adduct(fields: dict[str, str], default: str = "") -> str:
    for key in ("ADDUCT", "ADDUCTTYPE", "PRECURSORTYPE", "PRECURSOR_TYPE", "IONTYPE"):
        raw = fields.get(key) or fields.get(key.title()) or ""
        if raw:
            canon = normalize_adduct(raw) or raw.strip()
            if canon:
                return canon
    name = fields.get("NAME") or fields.get("COMPOUND_NAME") or fields.get("Compound_Name") or ""
    match = _ADDUCT_IN_TEXT.search(name)
    if match:
        return normalize_adduct(match.group(0)) or match.group(0)
    ionmode = (fields.get("IONMODE") or fields.get("ION_MODE") or "").lower()
    if "neg" in ionmode:
        return "[M-H]-"
    if "pos" in ionmode:
        return "[M+H]+"
    return default


def _parse_peaks_json(raw: Any) -> list[list[float]]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, list):
        out: list[list[float]] = []
        for pair in raw:
            if isinstance(pair, (list, tuple)) and len(pair) >= 2:
                try:
                    out.append([float(pair[0]), float(pair[1])])
                except (TypeError, ValueError):
                    continue
        return out
    text = str(raw).strip()
    if not text:
        return []
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        return []
    return _parse_peaks_json(parsed)


def _record(
    *,
    smiles: str,
    precursor_mz: float | None,
    adduct: str,
    spectrum_id: str = "",
    compound_name: str = "",
    peaks: list[list[float]] | None = None,
    source: str = "",
    molecular_formula: str = "",
) -> dict[str, Any] | None:
    smi = _clean(smiles)
    if not smi or smi.lower() in _EMPTY:
        return None
    mz: float | None
    try:
        mz = float(precursor_mz) if precursor_mz is not None and str(precursor_mz) != "" else None
    except (TypeError, ValueError):
        mz = None
    sid = _clean(spectrum_id)
    return {
        "smiles": smi,
        "precursor_mz": mz,
        "adduct": _clean(adduct),
        "molecule_id": sid or _clean(compound_name) or smi,
        "spectrum_id": sid,
        "compound_name": _clean(compound_name),
        "peaks": peaks or [],
        "source": _clean(source),
        "molecular_formula": _clean(molecular_formula),
    }


def parse_mgf(text: str, source: str = "gnps_mgf") -> list[dict[str, Any]]:
    """Parse a GNPS-style MGF. Peak lists are optional; SMILES is required."""
    rows: list[dict[str, Any]] = []
    for chunk in text.split("BEGIN IONS"):
        body = chunk.strip()
        if not body:
            continue
        if "END IONS" in body:
            body = body.split("END IONS", 1)[0]
        fields: dict[str, str] = {}
        peaks: list[list[float]] = []
        for line in body.splitlines():
            line = line.strip()
            if not line:
                continue
            if "=" in line and not (line[0].isdigit() or line[0] in ".-"):
                key, val = line.split("=", 1)
                fields[key.strip().upper()] = val.strip()
                continue
            parts = line.replace("\t", " ").split()
            if len(parts) >= 2:
                try:
                    peaks.append([float(parts[0]), float(parts[1])])
                except ValueError:
                    continue
        pep = fields.get("PEPMASS") or fields.get("PRECURSORMZ") or ""
        pep_mz = pep.split()[0] if pep else ""
        rec = _record(
            smiles=fields.get("SMILES") or "",
            precursor_mz=float(pep_mz) if pep_mz else None,
            adduct=infer_adduct(fields),
            spectrum_id=fields.get("SPECTRUMID") or fields.get("USI") or fields.get("SCANS") or "",
            compound_name=fields.get("NAME") or "",
            peaks=peaks,
            source=source,
            molecular_formula=fields.get("FORMULA") or fields.get("MOLECULAR_FORMULA") or "",
        )
        if rec is not None:
            rows.append(rec)
    return rows


def parse_gnps_json(payload: Any, source: str = "gnps_json") -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        if "SMILES" in payload or "smiles" in payload or "Precursor_MZ" in payload:
            items: Iterable[Any] = [payload]
        else:
            items = payload.values()
    elif isinstance(payload, list):
        items = payload
    else:
        return []
    rows: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        lower = {str(k).lower(): v for k, v in item.items()}
        fields = {str(k).upper(): _clean(v) for k, v in item.items()}
        mz = lower.get("precursor_mz") or lower.get("pepmass") or item.get("Precursor_MZ")
        rec = _record(
            smiles=_clean(lower.get("smiles") or item.get("SMILES")),
            precursor_mz=mz if mz is not None else None,
            adduct=infer_adduct(fields) or _clean(lower.get("adduct")),
            spectrum_id=_clean(
                lower.get("spectrum_id")
                or lower.get("spectrumid")
                or item.get("spectrum_id")
            ),
            compound_name=_clean(
                lower.get("compound_name") or item.get("Compound_Name") or lower.get("name")
            ),
            peaks=peaks_from_parts(
                peaks=lower.get("peaks_json") or lower.get("peaks")
            ).tolist(),
            source=source,
            molecular_formula=_clean(
                lower.get("formula") or lower.get("molecular_formula") or item.get("Formula")
            ),
        )
        if rec is not None:
            rows.append(rec)
    return rows


def records_to_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(columns=list(LIBRARY_TABLE_COLUMNS))
    df = pd.DataFrame.from_records(records)
    for col in LIBRARY_TABLE_COLUMNS:
        if col not in df.columns:
            df[col] = None
    return df.loc[:, list(LIBRARY_TABLE_COLUMNS)]


def parse_library_file(path: Path, max_json_bytes: int = 5_000_000) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".mgf":
        text = path.read_text(encoding="utf-8", errors="replace")
        return records_to_frame(parse_mgf(text, source=path.name))
    if suffix == ".json":
        if path.stat().st_size > max_json_bytes:
            raise ValueError(
                f"{path} is larger than {max_json_bytes} bytes; pass a slice, not ALL_GNPS.json"
            )
        payload = json.loads(path.read_text(encoding="utf-8"))
        return records_to_frame(parse_gnps_json(payload, source=path.name))
    if suffix in {".csv", ".tsv", ".parquet", ".pq"}:
        df = read_ranking_table(path, role="library") if suffix in {".parquet", ".pq"} else read_table(path)
        return standardize_library_frame(df, source=path.name)
    raise ValueError(f"unsupported library suffix: {path}")


def standardize_library_frame(df: pd.DataFrame, source: str = "") -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=list(LIBRARY_TABLE_COLUMNS))
    cols = discover_columns(df)
    smi_col = cols.get("smiles")
    if smi_col is None:
        # GNPS dumps sometimes only use SMILES already; try raw header.
        for cand in ("smiles", "SMILES", "normalized_smiles"):
            if cand in df.columns:
                smi_col = cand
                break
    if smi_col is None:
        return pd.DataFrame(columns=list(LIBRARY_TABLE_COLUMNS))
    mz_col = cols.get("precursor_mz")
    add_col = cols.get("adduct")
    id_col = cols.get("id")
    form_col = cols.get("formula")
    peaks_col = cols.get("peaks")
    if peaks_col is None:
        for cand in ("peaks", "peaks_json"):
            if cand in df.columns:
                peaks_col = cand
                break
    mz_peaks_col = cols.get("ms2_mzs")
    int_peaks_col = cols.get("ms2_intensities")
    records: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        rec = _record(
            smiles=row[smi_col],
            precursor_mz=row[mz_col] if mz_col else None,
            adduct=str(row[add_col]) if add_col else "",
            spectrum_id=str(row[id_col]) if id_col else "",
            compound_name="",
            peaks=peaks_from_parts(
                peaks=row[peaks_col] if peaks_col else None,
                mzs=row[mz_peaks_col] if mz_peaks_col else None,
                intensities=row[int_peaks_col] if int_peaks_col else None,
            ).tolist(),
            source=source,
            molecular_formula=str(row[form_col]) if form_col else "",
        )
        if rec is not None:
            records.append(rec)
    return records_to_frame(records)


def concat_libraries(frames: Iterable[pd.DataFrame], config: dict[str, Any] | None = None) -> pd.DataFrame:
    """Unify SMILES/mz/adduct onto competition-like headers for LibraryRanker.fit."""
    parts: list[pd.DataFrame] = []
    for df in frames:
        if df is None or getattr(df, "empty", True):
            continue
        cols = discover_columns(df, config)
        smi = cols.get("smiles")
        if smi is None:
            continue
        piece = pd.DataFrame({"normalized_smiles": df[smi].astype(str)})
        mz = cols.get("precursor_mz")
        if mz and mz in df.columns:
            piece["precursor_mz"] = pd.to_numeric(df[mz], errors="coerce")
        add = cols.get("adduct")
        if add and add in df.columns:
            piece["adduct"] = df[add].astype(str)
        form = cols.get("formula")
        if form and form in df.columns:
            piece["molecular_formula"] = df[form].astype(str)
        kid = cols.get("id")
        if kid and kid in df.columns:
            piece["molecule_id"] = df[kid].astype(str)
        peaks_col = cols.get("peaks")
        mz_peaks = cols.get("ms2_mzs")
        int_peaks = cols.get("ms2_intensities")
        peaks_seq = df[peaks_col].tolist() if peaks_col and peaks_col in df.columns else None
        mz_seq = df[mz_peaks].tolist() if mz_peaks and mz_peaks in df.columns else None
        int_seq = df[int_peaks].tolist() if int_peaks and int_peaks in df.columns else None
        if peaks_seq is not None or mz_seq is not None:
            peak_lists = extract_peak_lists(
                len(df), peaks=peaks_seq, mzs=mz_seq, intensities=int_seq
            )
            if any(p.shape[0] > 0 for p in peak_lists):
                piece["peaks"] = [p.tolist() for p in peak_lists]
        piece = piece[piece["normalized_smiles"].astype(str).str.strip() != ""]
        if not piece.empty:
            parts.append(piece)
    if not parts:
        return pd.DataFrame()
    return pd.concat(parts, ignore_index=True)


def _is_skipped_name(name: str) -> bool:
    low = name.lower()
    return any(part in low for part in _SKIP_NAME_PARTS)


def _looks_like_library_file(path: Path) -> bool:
    if not path.is_file():
        return False
    if _is_skipped_name(path.name):
        return False
    suffix = path.suffix.lower()
    if suffix not in {".parquet", ".pq", ".csv", ".tsv", ".mgf", ".json"}:
        return False
    low = path.name.lower()
    if low in {"gnpslibrary.json"}:
        return False
    tokens = ("library", "gnps", "massbank", "mona", "mmv", "external", "public")
    return any(tok in low for tok in tokens)


def iter_attached_library_paths(
    root: Path | None = None, *, include_test_fixtures: bool = False
) -> Iterator[Path]:
    root = root or ROOT
    found: list[Path] = []
    seen: set[Path] = set()
    folders = [root / "data" / "external"]
    if KAGGLE_INPUT.exists():
        folders.append(KAGGLE_INPUT)
        try:
            folders.extend(sorted(p for p in KAGGLE_INPUT.iterdir() if p.is_dir()))
        except OSError:
            pass
    if include_test_fixtures:
        folders.append(root / "tests" / "fixtures" / "public_library")
    for folder in folders:
        if not folder.exists():
            continue
        try:
            paths = sorted(folder.rglob("*")) if folder.is_dir() else [folder]
        except OSError:
            continue
        for path in paths:
            if not _looks_like_library_file(path):
                continue
            try:
                resolved = path.resolve()
            except OSError:
                resolved = path
            if resolved in seen:
                continue
            seen.add(resolved)
            found.append(path)
    tables = [p for p in found if p.suffix.lower() in {".parquet", ".pq", ".csv", ".tsv"}]
    if tables:
        parquet_stems = {p.stem for p in tables if p.suffix.lower() in {".parquet", ".pq"}}
        for path in tables:
            if path.suffix.lower() in {".csv", ".tsv"} and path.stem in parquet_stems:
                continue
            yield path
        return
    yield from found


def load_attached_libraries(
    root: Path | None = None,
    config: dict[str, Any] | None = None,
    *,
    include_test_fixtures: bool = False,
) -> list[pd.DataFrame]:
    _ = config
    frames: list[pd.DataFrame] = []
    for path in iter_attached_library_paths(root, include_test_fixtures=include_test_fixtures):
        try:
            df = parse_library_file(path)
        except Exception:
            continue
        if df is not None and not df.empty:
            frames.append(df)
    return frames


def library_frames_for_notebook(
    root: Path,
    config: dict[str, Any] | None = None,
    train_path: Path | None = None,
) -> list[pd.DataFrame]:
    """Competition train (if present) plus attached public libraries.

    Local pytest/smoke against ``tests/fixtures`` stays isolated so an external
    GNPS slice cannot change in-library MRR on the synthetic parquet.
    """
    from src.io_utils import find_train, read_ranking_table

    frames: list[pd.DataFrame] = []
    train = train_path if train_path is not None else find_train(root)
    if train is not None:
        use_dedupe = "fixtures" not in train.parts
        if use_dedupe:
            from legacy.library_sample import load_deduped_library

            scfg = (config or {}).get("library_sample") or {}
            max_spectra = int(scfg.get("max_spectra") or 400_000)
            frames.append(
                load_deduped_library(train, config, max_spectra=max_spectra)
            )
        else:
            frames.append(read_ranking_table(train, role="library", config=config))
    use_external = train is None or "fixtures" not in train.parts
    if use_external:
        frames.extend(load_attached_libraries(root, config, include_test_fixtures=False))
    return frames
