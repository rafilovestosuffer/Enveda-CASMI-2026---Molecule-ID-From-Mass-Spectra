"""Data discovery and column mapping. Never invent a column that is not present."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

import pandas as pd
import yaml

from src.metric import parse_ranked_smiles

ROOT = Path(__file__).resolve().parents[1]
KAGGLE_INPUT = Path("/kaggle/input")
KAGGLE_WORKING = Path("/kaggle/working")

# Official slug plus case/punctuation variants Kaggle uses under /kaggle/input.
COMPETITION_INPUT_DIR_NAMES = (
    "enveda-CASMI26-molecule-id-mass-spectra",
    "enveda-casmi26-molecule-id-mass-spectra",
    "enveda-casmi-26-molecule-id-mass-spectra",
)

LABEL_COLUMN_NORMS = {
    "normalizedsmiles",
    "smiles",
    "canonicalsmiles",
    "structure",
    "inchikey",
    "inchikey14",
    "molecularformula",
}

DEFAULT_CANDIDATES: dict[str, list[str]] = {
    "id": [
        "molecule_id",
        "id",
        "spectrum_id",
        "scan_id",
        "feature_id",
        "inchikey14",
    ],
    "smiles": [
        "normalized_smiles",
        "smiles",
        "SMILES",
        "canonical_smiles",
        "structure",
    ],
    "precursor_mz": [
        "precursor_mz",
        "precursor_mass",
        "PrecursorMZ",
        "pepmass",
        "mz",
        "precursor_m_z",
    ],
    "adduct": ["adduct"],
    "collision_energy": ["collision_energy_ev", "collision_energy"],
    "spectrum_id": ["spectrum_id"],
    "formula": ["molecular_formula"],
    "inchikey14": ["inchikey14"],
    "ingest_lib": ["ingest_lib"],
    "ms2_mzs": ["ms2_mzs"],
    "ms2_intensities": [
        "ms2_normalized_intensities",
        "ms2_intensities",
        "ms2_intensity",
    ],
    "peaks": ["peaks", "peaks_json"],
}

LIBRARY_LOGICAL = (
    "id",
    "smiles",
    "precursor_mz",
    "adduct",
    "collision_energy",
    "spectrum_id",
    "formula",
    "inchikey14",
    "ingest_lib",
    "ms2_mzs",
    "ms2_intensities",
    "peaks",
)
QUERY_LOGICAL = (
    "id",
    "precursor_mz",
    "adduct",
    "collision_energy",
    "spectrum_id",
    "ms2_mzs",
    "ms2_intensities",
    "peaks",
)


def load_config(root: Path | None = None) -> dict[str, Any]:
    root = root or ROOT
    path = root / "config.yaml"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def is_kaggle() -> bool:
    return KAGGLE_INPUT.exists()


def find_data_dirs(root: Path | None = None) -> list[Path]:
    """Ordered candidate folders that may contain train/test/sample_submission."""
    root = root or ROOT
    dirs: list[Path] = []
    seen: set[Path] = set()

    def _add(path: Path) -> None:
        resolved = path if path.exists() else path
        if resolved in seen:
            return
        seen.add(resolved)
        dirs.append(path)

    if KAGGLE_INPUT.exists():
        for name in COMPETITION_INPUT_DIR_NAMES:
            _add(KAGGLE_INPUT / name)
        for child in sorted(KAGGLE_INPUT.iterdir()):
            if child.is_dir():
                _add(child)
        _add(KAGGLE_INPUT)
    _add(root / "data" / "raw")
    _add(root / "data" / "processed")
    # Schema-faithful synthetic parquet before the older CSV fixtures.
    _add(root / "tests" / "fixtures" / "casmi_like")
    _add(root / "tests" / "fixtures")
    return dirs


def is_readable_table(path: Path) -> bool:
    """True when a table file is complete enough to open. Partial downloads fail."""
    if not path.is_file() or path.stat().st_size <= 0:
        return False
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        try:
            with path.open("rb") as handle:
                handle.seek(0, 2)
                if handle.tell() < 8:
                    return False
                handle.seek(-4, 2)
                if handle.read(4) != b"PAR1":
                    return False
            import pyarrow.parquet as pq

            pq.ParquetFile(path)
            return True
        except Exception:
            return False
    return True


def find_file(name_substrings: Sequence[str], root: Path | None = None) -> Path | None:
    needles = tuple(s.lower() for s in name_substrings)
    for folder in find_data_dirs(root):
        if not folder.exists():
            continue
        for path in sorted(folder.rglob("*")):
            if not path.is_file():
                continue
            low = path.name.lower()
            if all(n in low for n in needles) and is_readable_table(path):
                return path
    return None


def find_sample_submission(root: Path | None = None) -> Path | None:
    return find_file(["sample", "submission"], root) or find_file(
        ["sample_submission"], root
    )


def find_train(root: Path | None = None) -> Path | None:
    for candidate in (
        find_file(["train.parquet"], root),
        find_file(["train.csv"], root),
        find_file(["train"], root),
    ):
        if candidate is not None and "sample" not in candidate.name.lower():
            return candidate
    return None


def find_test(root: Path | None = None) -> Path | None:
    for candidate in (
        find_file(["test.parquet"], root),
        find_file(["test.csv"], root),
        find_file(["test"], root),
    ):
        if candidate is not None and "sample" not in candidate.name.lower():
            return candidate
    return None


def parquet_column_names(path: Path) -> list[str]:
    """Schema-only: column names, no row values."""
    import pyarrow.parquet as pq

    return [str(n) for n in pq.read_schema(path).names]


def table_column_names(path: Path) -> list[str]:
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        return parquet_column_names(path)
    if suffix in {".csv", ".tsv"}:
        sep = "\t" if suffix == ".tsv" else ","
        header = pd.read_csv(path, sep=sep, nrows=0)
        return [str(c) for c in header.columns]
    raise ValueError(f"unsupported table suffix: {path}")


def read_table(path: Path, **kwargs: Any) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        nrows = kwargs.pop("nrows", None)
        df = pd.read_parquet(path, **kwargs)
        if nrows is not None:
            return df.iloc[: int(nrows)].copy()
        return df
    if suffix in {".csv", ".tsv"}:
        sep = "\t" if suffix == ".tsv" else ","
        return pd.read_csv(path, sep=sep, **kwargs)
    raise ValueError(f"unsupported table suffix: {path}")


def _norm(name: str) -> str:
    return "".join(ch for ch in name.lower() if ch.isalnum())


def pick_column(columns: list[str], candidates: list[str]) -> str | None:
    cols = list(columns)
    by_norm = {_norm(c): c for c in cols}
    for cand in candidates:
        if cand in cols:
            return cand
        mapped = by_norm.get(_norm(cand))
        if mapped is not None:
            return mapped
    return None


def discover_column_map(
    columns: Sequence[str], config: dict[str, Any] | None = None
) -> dict[str, str | None]:
    cfg = config if config is not None else load_config()
    cands = cfg.get("column_candidates") or {}
    cols = [str(c) for c in columns]
    out: dict[str, str | None] = {}
    for logical, defaults in DEFAULT_CANDIDATES.items():
        out[logical] = pick_column(cols, list(cands.get(logical) or defaults))
    return out


def discover_columns(
    df: pd.DataFrame, config: dict[str, Any] | None = None
) -> dict[str, str | None]:
    return discover_column_map([str(c) for c in df.columns], config)


def usecols_for_role(
    available: Sequence[str],
    role: str,
    config: dict[str, Any] | None = None,
) -> list[str]:
    """Subset of real headers needed for library fit or query predict.

    Includes MS2 peak columns when those headers exist so LibraryRanker can
    score modified cosine. Missing peak columns are simply omitted.
    """
    mapping = discover_column_map(available, config)
    logicals = LIBRARY_LOGICAL if role == "library" else QUERY_LOGICAL
    cols: list[str] = []
    for logical in logicals:
        name = mapping.get(logical)
        if name and name not in cols:
            cols.append(name)
    return cols


def read_ranking_table(
    path: Path,
    role: str,
    config: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Load ranking columns plus MS2 peak arrays when those headers exist."""
    available = table_column_names(path)
    usecols = usecols_for_role(available, role, config)
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        if usecols:
            try:
                return pd.read_parquet(path, columns=usecols)
            except Exception:
                df = pd.read_parquet(path)
                keep = [c for c in usecols if c in df.columns]
                return df[keep].copy() if keep else df
        return pd.read_parquet(path)
    df = read_table(path)
    keep = [c for c in usecols if c in df.columns]
    return df[keep].copy() if keep else df


def drop_label_columns(df: pd.DataFrame, id_col: str | None = None) -> pd.DataFrame:
    """Strip structure labels from a query table so inference cannot use them."""
    drop = [
        c
        for c in df.columns
        if _norm(str(c)) in LABEL_COLUMN_NORMS and (id_col is None or str(c) != id_col)
    ]
    return df.drop(columns=drop) if drop else df


def submission_template_columns(root: Path | None = None) -> tuple[str, str]:
    """Use sample_submission headers when present; otherwise the official names."""
    sample = find_sample_submission(root)
    if sample is not None:
        header = read_table(sample, nrows=0)
        cols = [str(c) for c in header.columns]
        if len(cols) >= 2:
            return cols[0], cols[1]
        if len(cols) == 1:
            return cols[0], "smiles"
    return "molecule_id", "smiles"


def sample_submission_ids(root: Path | None = None, id_col: str | None = None) -> list[str] | None:
    sample = find_sample_submission(root)
    if sample is None:
        return None
    df = read_table(sample)
    col = id_col or str(df.columns[0])
    if col not in df.columns:
        col = str(df.columns[0])
    return df[col].astype(str).tolist()


def load_query_features(root: Path | None = None, config: dict[str, Any] | None = None) -> pd.DataFrame:
    """Test spectra (multi-row per molecule_id). Labels are dropped if present."""
    cfg = config if config is not None else load_config(root)
    test = find_test(root)
    if test is None:
        sample = find_sample_submission(root)
        if sample is None:
            raise FileNotFoundError(
                "No test table or sample_submission. Accept rules / attach the "
                "competition dataset, or keep tests/fixtures/casmi_like."
            )
        df = read_table(sample)
        id_col = str(df.columns[0])
        return df[[id_col]].copy()
    df = read_ranking_table(test, role="query", config=cfg)
    cols = discover_columns(df, cfg)
    return drop_label_columns(df, id_col=cols.get("id"))


def write_json(path: Path, payload: Any, indent: int | None = 2) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=indent) + "\n", encoding="utf-8")


def read_freeze_columns(
    path: Path, config: dict[str, Any] | None = None
) -> tuple[pd.DataFrame, dict[str, str | None]]:
    """Load only id / SMILES / InChIKey14 for a molecule-level freeze.

    Never pull peak arrays or the rest of a multi-GB train parquet.
    """
    available = table_column_names(path)
    cols = discover_column_map(available, config)
    needed: list[str] = []
    for logical in ("id", "smiles", "inchikey14"):
        name = cols.get(logical)
        if name and name not in needed:
            needed.append(name)
    if not needed:
        raise ValueError(f"no freeze columns in {path}: {available}")
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        df = pd.read_parquet(path, columns=needed)
    else:
        df = read_table(path, usecols=needed)
    return df, cols


def validate_submission_frame(rows: pd.DataFrame, id_col: str, smiles_col: str) -> pd.DataFrame:
    """Enforce the official CSV contract: unique ids, no nulls, ≤25 guesses."""
    if id_col not in rows.columns or smiles_col not in rows.columns:
        raise ValueError(f"submission needs {id_col} and {smiles_col}")
    out = rows[[id_col, smiles_col]].copy()
    out[id_col] = out[id_col].astype(str)
    out[smiles_col] = out[smiles_col].astype(str)
    if out.empty:
        raise ValueError("submission is empty")
    if out[id_col].isna().any() or out[smiles_col].isna().any():
        raise ValueError("nulls in molecule_id or smiles are rejected by the host")
    if out[id_col].duplicated().any():
        out = out.drop_duplicates(subset=[id_col], keep="first")
    if out[smiles_col].isna().any() or (out[smiles_col].str.strip() == "").any():
        raise ValueError("null or empty smiles cells are rejected by the host")
    trimmed = []
    for cell in out[smiles_col].tolist():
        parts = parse_ranked_smiles(cell, k=25)
        if not parts:
            raise ValueError("empty ranked SMILES cell")
        trimmed.append(";".join(parts[:25]))
    out[smiles_col] = trimmed
    return out


def write_submission(
    rows: pd.DataFrame,
    path: Path,
    id_col: str,
    smiles_col: str,
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = validate_submission_frame(rows, id_col, smiles_col)
    out.to_csv(path, index=False)
    return path
