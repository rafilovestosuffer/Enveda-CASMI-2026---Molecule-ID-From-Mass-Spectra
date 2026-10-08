"""Copy licensed public snapshots into the Kaggle dataset folder. No competition rows."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data" / "external"
DEST = ROOT / "data" / "kaggle_public_dbs"
FILES = (
    "public_library.parquet",
    "formula_isomers.parquet",
    "STRUCTURE_SOURCE.json",
    "SOURCE.json",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.parse_args(argv)
    DEST.mkdir(parents=True, exist_ok=True)
    copied = []
    for name in FILES:
        src = SRC / name
        if not src.exists():
            print(f"skip missing {src}")
            continue
        dest = DEST / name
        shutil.copy2(src, dest)
        copied.append(f"{name}:{dest.stat().st_size}")
    print("copied", " ".join(copied))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
