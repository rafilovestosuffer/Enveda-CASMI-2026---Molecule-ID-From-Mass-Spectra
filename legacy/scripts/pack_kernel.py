"""Copy the legacy scoring code into legacy/kaggle_kernels/ for an internet-off push.

Legacy (public 0.057). Since 9 Oct 2026 the bundle mirrors the repo: src/ (metric, io_utils, cv) plus legacy/.
Re-check train_baseline.py imports before any re-push.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "legacy" / "kaggle_kernels"
USERNAME_DEFAULT = "rafiurrahman01"
KERNEL_SLUG = "enveda-casmi-baseline"


def _copytree(src: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(
        src,
        dest,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"),
    )


def write_metadata(username: str) -> Path:
    meta = {
        "id": f"{username}/{KERNEL_SLUG}",
        "title": "enveda-casmi-baseline",
        "code_file": "train_baseline.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": False,
        "enable_internet": False,
        "dataset_sources": [
            f"{username}/enveda-casmi-public-dbs",
            f"{username}/enveda-casmi-src",
            f"{username}/enveda-casmi-wheels",
        ],
        "competition_sources": ["enveda-CASMI26-molecule-id-mass-spectra"],
        "kernel_sources": [],
        "model_sources": [],
    }
    path = DEST / "kernel-metadata.json"
    path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pack the internet-off scoring kernel.")
    parser.add_argument("--username", default=USERNAME_DEFAULT)
    args = parser.parse_args(argv)
    DEST.mkdir(parents=True, exist_ok=True)
    _copytree(ROOT / "src", DEST / "src")
    leg_dest = DEST / "legacy"
    leg_dest.mkdir(exist_ok=True)
    for mod in (ROOT / "legacy").glob("*.py"):
        shutil.copy2(mod, leg_dest / mod.name)
    nb_dest = leg_dest / "notebooks"
    nb_dest.mkdir(exist_ok=True)
    shutil.copy2(ROOT / "legacy" / "notebooks" / "submission_baseline.py", nb_dest / "submission_baseline.py")
    init = ROOT / "legacy" / "notebooks" / "__init__.py"
    if init.exists():
        shutil.copy2(init, nb_dest / "__init__.py")
    shutil.copy2(ROOT / "config.yaml", DEST / "config.yaml")
    write_metadata(args.username)
    print(f"packed {DEST} kernel={args.username}/{KERNEL_SLUG} internet=off")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
