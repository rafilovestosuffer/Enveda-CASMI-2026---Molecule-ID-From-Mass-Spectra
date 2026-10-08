"""Build formula → isomer SMILES parquet from a public structure SDF.

Default source: ChEBI SDF LITE, 3-star only (~15 MB gz). Freely public,
CC BY 4.0, equally accessible. Not NIST. Not a full COCONUT dump.

Kill switch: byte cap (gzip must be complete — no truncated gz), compound
cap (default 50k), wall-clock budget (~15 min). Swap the full ChEBI SDF
later with ``--source full --max-bytes 200000000``.

Never prints SMILES. Counts, bytes, and URLs only.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legacy.structure_index import (  # noqa: E402
    DEFAULT_MAX_PER_FORMULA,
    save_structure_index,
    structure_index_from_sdf,
)

CHEBI_FTP = "https://ftp.ebi.ac.uk/pub/databases/chebi/SDF"
CHEBI_DOWNLOADS = "https://www.ebi.ac.uk/chebi/downloads"
CHEBI_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
CHEBI_FTP_LICENSE = f"{CHEBI_FTP}/LICENSE"

SOURCES: dict[str, dict[str, str]] = {
    "lite3star": {
        "url": f"{CHEBI_FTP}/chebi_lite_3_stars.sdf.gz",
        "filename": "chebi_lite_3_stars.sdf.gz",
        "label": "ChEBI SDF LITE (3-star only)",
        "size_note": "~15 MB gzipped; documented 5k–50k compound slice cap",
    },
    "lite": {
        "url": f"{CHEBI_FTP}/chebi_lite.sdf.gz",
        "filename": "chebi_lite.sdf.gz",
        "label": "ChEBI SDF LITE (all stars)",
        "size_note": "~64 MB gzipped; 3-star plus 1/2-star; still CC BY 4.0, not the 139 MB full SDF",
    },
    "full": {
        "url": f"{CHEBI_FTP}/chebi.sdf.gz",
        "filename": "chebi.sdf.gz",
        "label": "ChEBI SDF full",
        "size_note": "~139 MB gzipped — opt-in later, not the 15–20 min loop",
    },
}

DEFAULT_SOURCE = "lite3star"
DEFAULT_MAX_BYTES = 20_000_000
DEFAULT_MAX_COMPOUNDS = 50_000
DEFAULT_TIME_BUDGET_SEC = 900
CHUNK = 64 * 1024


def _download_complete(url: str, dest: Path, max_bytes: int, timeout: int) -> dict[str, Any]:
    """Download a gzip without truncating. Oversize remote → error, no partial gz."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "enveda-casmi-harness/0.1"})
    tmp = dest.with_suffix(dest.suffix + ".part")
    got = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            cl = resp.headers.get("Content-Length")
            if cl:
                try:
                    remote = int(cl)
                except ValueError:
                    remote = 0
                if remote > int(max_bytes):
                    raise RuntimeError(
                        f"remote_too_large bytes={remote} max_bytes={max_bytes} "
                        "use --source lite3star or raise --max-bytes"
                    )
            with tmp.open("wb") as out:
                while True:
                    chunk = resp.read(CHUNK)
                    if not chunk:
                        break
                    got += len(chunk)
                    if got > int(max_bytes):
                        raise RuntimeError(
                            f"download_exceeded_max_bytes got={got} max_bytes={max_bytes}"
                        )
                    out.write(chunk)
        tmp.replace(dest)
    except Exception:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
        raise
    return {"url": url, "bytes": got, "path": str(dest), "truncated": False}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Build formula-isomer parquet from ChEBI SDF")
    p.add_argument(
        "--source",
        default=DEFAULT_SOURCE,
        choices=sorted(SOURCES),
        help="lite3star = default 15 MB 3-star slice; lite = all-star lite (~64 MB); full = later opt-in",
    )
    p.add_argument(
        "--input",
        type=Path,
        default=None,
        help="Local SDF or SDF.GZ (skip download). Tests / already-fetched dumps.",
    )
    p.add_argument("--url", default="", help="Override download URL")
    p.add_argument("--out-dir", type=Path, default=ROOT / "data" / "external")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p.add_argument("--max-compounds", type=int, default=DEFAULT_MAX_COMPOUNDS)
    p.add_argument("--max-per-formula", type=int, default=DEFAULT_MAX_PER_FORMULA)
    p.add_argument("--time-budget-sec", type=int, default=DEFAULT_TIME_BUDGET_SEC)
    p.add_argument("--force", action="store_true", help="Re-download even if gz exists")
    args = p.parse_args(argv)

    spec = SOURCES[str(args.source)]
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = out_dir / "formula_isomers.parquet"
    meta_path = out_dir / "STRUCTURE_SOURCE.json"
    t0 = time.monotonic()
    budget = max(30, int(args.time_budget_sec))
    capped = False
    cap_reason = ""
    download_info: dict[str, Any] = {}
    sdf_path: Path

    if args.input is not None:
        sdf_path = args.input
        if not sdf_path.is_file():
            print(f"input_missing path={sdf_path}")
            return 1
        download_info = {
            "url": "",
            "bytes": int(sdf_path.stat().st_size),
            "path": str(sdf_path),
            "reused": True,
            "local_input": True,
        }
        print(f"> local_sdf bytes={download_info['bytes']} (no SMILES logged)")
    else:
        url = args.url.strip() or spec["url"]
        sdf_path = out_dir / spec["filename"]
        try:
            if args.force or not sdf_path.exists():
                remain = max(30, int(budget - (time.monotonic() - t0)))
                print(f"> GET {url} max_bytes={int(args.max_bytes)} timeout={min(180, remain)}", flush=True)
                download_info = _download_complete(
                    url, sdf_path, max_bytes=int(args.max_bytes), timeout=min(180, remain)
                )
                print(f"downloaded bytes={download_info['bytes']} path={sdf_path.name}", flush=True)
            else:
                download_info = {
                    "url": url,
                    "bytes": int(sdf_path.stat().st_size),
                    "path": str(sdf_path),
                    "reused": True,
                }
                print(f"> reuse {sdf_path.name} bytes={download_info['bytes']}", flush=True)
        except Exception as exc:
            print(f"download_failed error={type(exc).__name__} detail={exc}")
            return 1

    elapsed = time.monotonic() - t0
    if elapsed >= budget:
        print(f"time_budget_before_parse sec={elapsed:.1f}")
        return 1

    max_compounds = int(args.max_compounds) if args.max_compounds else 0
    cap_reason = ""
    parse_capped = False
    print("parse_sdf start (one-pass formula+InChIKey; counts only)", flush=True)
    stats: dict[str, int] = {}
    index = structure_index_from_sdf(
        sdf_path,
        max_per_formula=int(args.max_per_formula),
        max_compounds=max_compounds,
        time_budget_sec=budget,
        t0=t0,
        progress_every=5000,
        stats=stats,
    )
    n_parsed = int(stats.get("n_parsed") or index.n_compounds)
    if max_compounds and n_parsed >= max_compounds:
        parse_capped = True
        cap_reason = f"max_compounds={max_compounds}"
    if (time.monotonic() - t0) >= budget:
        parse_capped = True
        cap_reason = cap_reason or f"time_budget_sec={budget}"
    capped = parse_capped

    n_rows = save_structure_index(index, parquet_path)
    parquet_bytes = int(parquet_path.stat().st_size) if parquet_path.exists() else 0
    elapsed = round(time.monotonic() - t0, 1)
    meta = {
        "source": spec["label"],
        "slice": args.source,
        "url": download_info.get("url") or spec["url"],
        "docs": CHEBI_DOWNLOADS,
        "license": "CC BY 4.0",
        "license_url": CHEBI_LICENSE,
        "ftp_license": CHEBI_FTP_LICENSE,
        "license_note": (
            "ChEBI is freely public and equally accessible (CC BY 4.0). "
            "Not NIST-proprietary. Not competition train/test. Full COCONUT "
            f"dump is out of the 15–20 minute loop. This build is {spec['label']}."
        ),
        "sdf": sdf_path.name,
        "sdf_bytes": int(download_info.get("bytes") or 0),
        "n_sdf_parent_smiles": n_parsed,
        "n_compounds": int(index.n_compounds),
        "n_formulas": int(index.n_formulas),
        "n_rows": n_rows,
        "max_per_formula": int(args.max_per_formula),
        "max_compounds": max_compounds,
        "parquet_bytes": parquet_bytes,
        "columns": ["formula", "smiles"],
        "capped": capped,
        "cap_reason": cap_reason,
        "elapsed_sec": elapsed,
        "size_note": spec["size_note"],
        "full_later": (
            "python scripts/build_structure_index.py --source full "
            "--max-bytes 200000000 --max-compounds 200000 --time-budget-sec 900"
        ),
        "parquet": parquet_path.name,
        "equal_access": True,
        "nist": False,
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(
        f"wrote {parquet_path.name} compounds={meta['n_compounds']} "
        f"formulas={meta['n_formulas']} bytes={parquet_bytes} "
        f"sdf_parents={n_parsed} capped={capped} cap_reason={cap_reason!r} "
        f"elapsed_sec={elapsed} max_per_formula={args.max_per_formula}",
        flush=True,
    )
    print("kaggle_attach_later=formula_isomers.parquet internet_off_notebook=true", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
