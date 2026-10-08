"""Print column names, dtypes, and row counts. Never print cell values."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.io_utils import find_sample_submission, find_test, find_train  # noqa: E402


def _parquet_schema(path: Path) -> tuple[list[str], list[str], int]:
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(path)
    schema = pf.schema_arrow
    names = [str(n) for n in schema.names]
    dtypes = [str(schema.field(i).type) for i in range(len(names))]
    n_rows = int(pf.metadata.num_rows)
    return names, dtypes, n_rows


def _csv_schema(path: Path) -> tuple[list[str], list[str], int]:
    import pandas as pd

    header = pd.read_csv(path, nrows=0)
    names = [str(c) for c in header.columns]
    dtypes = [str(header.dtypes[c]) for c in header.columns]
    # Count rows without loading values into a report: line count minus header.
    with path.open(encoding="utf-8") as f:
        n = max(0, sum(1 for _ in f) - 1)
    return names, dtypes, n


def inspect_path(path: Path) -> dict:
    suffix = path.suffix.lower()
    if suffix in {".parquet", ".pq"}:
        names, dtypes, n_rows = _parquet_schema(path)
    elif suffix in {".csv", ".tsv"}:
        names, dtypes, n_rows = _csv_schema(path)
    else:
        raise ValueError(f"unsupported suffix: {path}")
    return {
        "path": str(path),
        "n_rows": n_rows,
        "n_columns": len(names),
        "columns": [{"name": n, "dtype": d} for n, d in zip(names, dtypes)],
    }


def format_report(info: dict) -> str:
    lines = [
        f"file: {info['path']}",
        f"n_rows: {info['n_rows']}",
        f"n_columns: {info['n_columns']}",
        "columns:",
    ]
    for col in info["columns"]:
        lines.append(f"  - {col['name']}: {col['dtype']}")
    lines.append("values: omitted (schema only)")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Schema-only inspect (names, dtypes, row counts). No cell values."
    )
    parser.add_argument("--path", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    paths: list[Path] = []
    if args.path:
        paths.append(args.path)
    else:
        for finder in (find_train, find_test, find_sample_submission):
            found = finder(args.root)
            if found is not None:
                paths.append(found)
    if not paths:
        print(
            "No tables found. Accept rules and python scripts/kaggle_ops.py download, "
            "or keep tests/fixtures/casmi_like.",
            file=sys.stderr,
        )
        return 1
    for path in paths:
        print(format_report(inspect_path(path)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
