"""One-spectrum-per-InChIKey14 library load. Avoids holding 2.5e6 peak lists."""

from __future__ import annotations

from typing import Any, Iterable

import pandas as pd

from src.io_utils import (
    discover_column_map,
    read_ranking_table,
    table_column_names,
    usecols_for_role,
)

DEFAULT_MAX_SPECTRA = 400_000


def _peak_count_series(df: pd.DataFrame, n_peaks_col: str | None) -> pd.Series:
    if n_peaks_col and n_peaks_col in df.columns:
        return pd.to_numeric(df[n_peaks_col], errors="coerce").fillna(0).astype(int)
    return pd.Series(1, index=df.index, dtype=int)


def choose_spectrum_ids(
    meta: pd.DataFrame,
    *,
    key_col: str,
    row_id_col: str,
    n_peaks_col: str | None = None,
    exclude_keys: Iterable[str] | None = None,
    include_keys: Iterable[str] | None = None,
    max_spectra: int | None = DEFAULT_MAX_SPECTRA,
) -> list[str]:
    """Keep the highest-peak spectrum per InChIKey14 (or molecule_id)."""
    if meta.empty:
        return []
    work = pd.DataFrame(
        {
            "key": meta[key_col].map(lambda v: str(v).strip() if pd.notna(v) else ""),
            "row_id": meta[row_id_col].map(lambda v: str(v) if pd.notna(v) else ""),
            "n_peaks": _peak_count_series(meta, n_peaks_col).to_numpy(),
        }
    )
    work = work[(work["key"] != "") & (work["row_id"] != "")]
    if include_keys is not None:
        allowed = {str(k) for k in include_keys}
        work = work[work["key"].isin(allowed)]
    if exclude_keys:
        blocked = {str(k) for k in exclude_keys}
        work = work[~work["key"].isin(blocked)]
    if work.empty:
        return []
    work = work.sort_values(["key", "n_peaks", "row_id"], ascending=[True, False, True])
    picked = work.drop_duplicates("key", keep="first")
    if max_spectra and len(picked) > int(max_spectra):
        picked = picked.nlargest(int(max_spectra), "n_peaks")
    return picked["row_id"].tolist()


def _meta_columns(available: list[str], cols: dict[str, str | None]) -> list[str]:
    needed: list[str] = []
    for logical in ("inchikey14", "id", "spectrum_id"):
        name = cols.get(logical)
        if name and name not in needed:
            needed.append(name)
    if "num_peaks" in available and "num_peaks" not in needed:
        needed.append("num_peaks")
    return needed


def _row_id_col(cols: dict[str, str | None], available: list[str]) -> str:
    if "_row" in available:
        return "_row"
    if cols.get("spectrum_id") and cols["spectrum_id"] in available:
        return cols["spectrum_id"]
    if cols.get("id") and cols["id"] in available and cols["id"] != cols.get("inchikey14"):
        return cols["id"]
    return available[0]


def _key_col(cols: dict[str, str | None], available: list[str]) -> str:
    if cols.get("inchikey14") and cols["inchikey14"] in available:
        return cols["inchikey14"]
    if cols.get("id") and cols["id"] in available:
        return cols["id"]
    return available[0]


def read_library_meta(path, config: dict[str, Any] | None = None) -> pd.DataFrame:
    available = table_column_names(path)
    cols = discover_column_map(available, config)
    meta_cols = _meta_columns(available, cols)
    suffix = str(path).lower()
    if suffix.endswith(".parquet") or suffix.endswith(".pq"):
        df = pd.read_parquet(path, columns=meta_cols)
    else:
        df = pd.read_csv(path, usecols=meta_cols)
    df = df.reset_index(drop=True)
    df["_row"] = range(len(df))
    return df


def _group_spans(pf) -> list[tuple[int, int, int]]:
    spans: list[tuple[int, int, int]] = []
    offset = 0
    for i in range(pf.num_row_groups):
        n = int(pf.metadata.row_group(i).num_rows)
        spans.append((i, offset, offset + n))
        offset += n
    return spans


def read_ranking_rows_by_id(
    path,
    keep_ids: set[str],
    *,
    role: str = "library",
    config: dict[str, Any] | None = None,
    id_col: str,
) -> pd.DataFrame:
    """Load ranking+peak columns only for kept spectrum/molecule ids.

    Parquet row groups that contain none of the kept ``_row`` ids are skipped.
    Hits inside a group are streamed in small batches so peak lists from the
    other ~2.5e6 rows never sit in RAM together.
    """
    if not keep_ids:
        return pd.DataFrame()
    available = table_column_names(path)
    usecols = usecols_for_role(available, role, config)
    if id_col not in usecols and id_col in available:
        usecols = [id_col, *usecols]
    suffix = str(path).lower()
    if suffix.endswith(".parquet") or suffix.endswith(".pq"):
        import pyarrow.parquet as pq

        pf = pq.ParquetFile(path)
        keep_idx = {int(x) for x in keep_ids} if id_col == "_row" else None
        keep_str = None if keep_idx is not None else {str(x) for x in keep_ids}
        parts: list[pd.DataFrame] = []
        if keep_idx is not None:
            spans = _group_spans(pf)
            print(
                f"parquet_scan row_groups={len(spans)} keep={len(keep_idx)}",
                flush=True,
            )
            decoded = 0
            batch_rows = 256
            for gid, start, end in spans:
                wanted = {r - start for r in keep_idx if start <= r < end}
                if not wanted:
                    continue
                local_off = 0
                group_hits: list[pd.DataFrame] = []
                for batch in pf.iter_batches(
                    columns=usecols, batch_size=batch_rows, row_groups=[gid]
                ):
                    n = int(batch.num_rows)
                    local = [j for j in range(n) if (local_off + j) in wanted]
                    local_off += n
                    if not local:
                        del batch
                        continue
                    group_hits.append(batch.take(local).to_pandas())
                    del batch
                decoded += 1
                if group_hits:
                    parts.append(pd.concat(group_hits, ignore_index=True))
                del group_hits
                if decoded == 1 or decoded % 5 == 0:
                    print(
                        f"parquet_scan decoded_groups={decoded} "
                        f"hits={sum(len(p) for p in parts)}",
                        flush=True,
                    )
            return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
        for batch in pf.iter_batches(columns=usecols, batch_size=512):
            chunk = batch.to_pandas()
            del batch
            if id_col not in chunk.columns:
                continue
            hit = chunk[chunk[id_col].astype(str).isin(keep_str or set())]
            del chunk
            if not hit.empty:
                parts.append(hit)
        return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    df = read_ranking_table(path, role=role, config=config)
    return df[df[id_col].astype(str).isin(keep_ids)].copy()


def load_deduped_library(
    path,
    config: dict[str, Any] | None = None,
    *,
    exclude_keys: Iterable[str] | None = None,
    include_keys: Iterable[str] | None = None,
    max_spectra: int | None = DEFAULT_MAX_SPECTRA,
) -> pd.DataFrame:
    """One highest-peak spectrum per InChIKey14 from a large train parquet."""
    available = table_column_names(path)
    cols = discover_column_map(available, config)
    meta = read_library_meta(path, config)
    key_col = _key_col(cols, list(meta.columns))
    row_id_col = _row_id_col(cols, list(meta.columns))
    keep = choose_spectrum_ids(
        meta,
        key_col=key_col,
        row_id_col=row_id_col,
        n_peaks_col="num_peaks" if "num_peaks" in meta.columns else None,
        exclude_keys=exclude_keys,
        include_keys=include_keys,
        max_spectra=max_spectra,
    )
    del meta
    return read_ranking_rows_by_id(
        path, set(keep), role="library", config=config, id_col=row_id_col
    )
