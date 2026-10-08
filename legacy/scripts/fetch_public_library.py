"""Download SMALL public spectral-library slices (not competition data).

Default: a few native GNPS catalog libraries (type=GNPS / CC0 default),
merged into ``data/external/public_library.parquet``. Target **1k–10k**
spectra, not millions.

Kill switch: per-file byte cap + total byte cap + max_spectra + wall-clock
budget (~15 min). Do **not** start ``ALL_GNPS`` or a multi-hour mirror.
Swap a larger dump later with ``--library GNPS-LIBRARY --max-bytes 200000000``
after the m/z index exists.

Never prints SMILES / peak values. Schema names, dtypes, and counts only.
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

from legacy.public_library import (  # noqa: E402
    DEFAULT_GNPS_LIBRARY,
    DEFAULT_GNPS_SLICES,
    GNPS_CATALOG_URL,
    GNPS_DOCS_URL,
    GNPS_MGF_URL,
    SKIP_GNPS_LIBRARIES,
    catalog_library_allowed,
    merge_library_frames,
    parse_mgf,
    records_to_frame,
    select_catalog_libraries,
)

DEFAULT_MAX_BYTES_PER = 12_000_000
DEFAULT_MAX_TOTAL_BYTES = 40_000_000
DEFAULT_MAX_SPECTRA = 8_000
DEFAULT_TIME_BUDGET_SEC = 900
CHUNK = 64 * 1024


def _download(url: str, dest: Path, max_bytes: int, timeout: int = 90) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    truncated = False
    got = 0
    req = urllib.request.Request(url, headers={"User-Agent": "enveda-casmi-harness/0.1"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        with dest.open("wb") as out:
            while True:
                chunk = resp.read(CHUNK)
                if not chunk:
                    break
                if got + len(chunk) > max_bytes:
                    remain = max_bytes - got
                    if remain > 0:
                        out.write(chunk[:remain])
                        got += remain
                    truncated = True
                    break
                out.write(chunk)
                got += len(chunk)
    if truncated and dest.suffix.lower() == ".mgf":
        text = dest.read_text(encoding="utf-8", errors="replace")
        last = text.rfind("END IONS")
        if last != -1:
            dest.write_text(text[: last + len("END IONS")] + "\n", encoding="utf-8")
    return {"url": url, "bytes": got, "truncated": truncated, "path": str(dest)}


def _load_catalog(url: str, dest: Path | None = None) -> list[Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "enveda-casmi-harness/0.1"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        raw = resp.read()
    if dest is not None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    payload = json.loads(raw.decode("utf-8"))
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        return [{"library": k, **(v if isinstance(v, dict) else {"type": "GNPS"})} for k, v in payload.items()]
    return []


def _write_tables(df, parquet_path: Path, csv_path: Path) -> None:
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(parquet_path, index=False)
    csv_df = df.copy()
    if "peaks" in csv_df.columns:
        csv_df["peaks"] = csv_df["peaks"].map(
            lambda p: p if isinstance(p, str) else json.dumps(p)
        )
    csv_df.to_csv(csv_path, index=False)


def _parse_library_list(raw: str) -> list[str]:
    if not raw:
        return []
    return [part.strip() for part in raw.replace(";", ",").split(",") if part.strip()]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Fetch small public GNPS library slices")
    p.add_argument(
        "--library",
        default="",
        help="Single GNPS library id (legacy). Prefer --libraries.",
    )
    p.add_argument(
        "--libraries",
        default="",
        help="Comma-separated GNPS library ids. Default: small type=GNPS slices.",
    )
    p.add_argument("--url", default="", help="Override MGF URL (single-library only)")
    p.add_argument("--out-dir", type=Path, default=ROOT / "data" / "external")
    p.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES_PER, help="Per-file cap")
    p.add_argument("--max-total-bytes", type=int, default=DEFAULT_MAX_TOTAL_BYTES)
    p.add_argument("--max-spectra", type=int, default=DEFAULT_MAX_SPECTRA, help="Merged row cap")
    p.add_argument("--time-budget-sec", type=int, default=DEFAULT_TIME_BUDGET_SEC)
    p.add_argument("--force", action="store_true", help="Re-download even if MGF exists")
    p.add_argument(
        "--no-catalog",
        action="store_true",
        help="Do not fetch gnpslibrary.json (use the requested names as-is)",
    )
    args = p.parse_args(argv)

    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = out_dir / "public_library.parquet"
    csv_path = out_dir / "public_library.csv"
    meta_path = out_dir / "SOURCE.json"
    catalog_path = out_dir / "gnpslibrary.json"

    requested = _parse_library_list(args.libraries)
    if args.library.strip():
        requested = [args.library.strip()] + requested

    catalog: list[Any] | None = None
    if not args.no_catalog:
        try:
            print(f"> GET catalog {GNPS_CATALOG_URL}")
            catalog = _load_catalog(GNPS_CATALOG_URL, dest=catalog_path)
            print(f"catalog entries={len(catalog)} path={catalog_path.name}")
        except Exception as exc:
            print(f"catalog fetch failed ({type(exc).__name__}); using requested/default names")
            catalog = None

    names = select_catalog_libraries(
        catalog,
        requested=requested or None,
        include_extra=not requested,
    )
    if not names:
        names = [DEFAULT_GNPS_LIBRARY]
        print("no allowed catalog slices; falling back to MMV_POSITIVE")

    t0 = time.monotonic()
    budget = max(30, int(args.time_budget_sec))
    max_per = int(args.max_bytes)
    max_total = int(args.max_total_bytes)
    max_spectra = int(args.max_spectra) if args.max_spectra else 0
    total_bytes = 0
    frames = []
    fetched: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    capped = False
    cap_reason = ""

    for lib_id in names:
        elapsed = time.monotonic() - t0
        if elapsed >= budget:
            capped = True
            cap_reason = f"time_budget_sec={budget}"
            skipped.append({"library": lib_id, "reason": cap_reason})
            break
        if total_bytes >= max_total:
            capped = True
            cap_reason = f"max_total_bytes={max_total}"
            skipped.append({"library": lib_id, "reason": cap_reason})
            break
        if max_spectra and sum(len(f) for f in frames) >= max_spectra:
            capped = True
            cap_reason = f"max_spectra={max_spectra}"
            skipped.append({"library": lib_id, "reason": cap_reason})
            break
        # Opt-in dumps (GNPS-LIBRARY) are allowed only when explicitly requested.
        explicit = bool(requested) and lib_id in set(requested)
        if not catalog_library_allowed(lib_id, allow_opt_in=explicit):
            skipped.append({"library": lib_id, "reason": "not_allowed_type_or_skip_list"})
            continue

        remain_total = max_total - total_bytes
        cap = min(max_per, remain_total)
        if cap <= 0:
            capped = True
            cap_reason = f"max_total_bytes={max_total}"
            break

        url = args.url.strip() if (args.url.strip() and len(names) == 1) else GNPS_MGF_URL.format(library=lib_id)
        mgf_path = out_dir / f"gnps_{lib_id.lower().replace('-', '_')}.mgf"
        info: dict[str, Any]
        try:
            if args.force or not mgf_path.exists():
                remain_time = max(15, int(budget - (time.monotonic() - t0)))
                print(f"> GET {url} max_bytes={cap} timeout={min(90, remain_time)}")
                info = _download(url, mgf_path, max_bytes=cap, timeout=min(90, remain_time))
                print(
                    f"downloaded library={lib_id} bytes={info['bytes']} "
                    f"truncated={info['truncated']} path={mgf_path.name}"
                )
            else:
                info = {
                    "url": url,
                    "bytes": int(mgf_path.stat().st_size),
                    "truncated": False,
                    "path": str(mgf_path),
                    "reused": True,
                }
                print(f"> reuse {mgf_path.name} bytes={info['bytes']}")
        except Exception as exc:
            skipped.append({"library": lib_id, "reason": f"download_{type(exc).__name__}"})
            print(f"skip library={lib_id} error={type(exc).__name__}")
            continue

        total_bytes += int(info["bytes"])
        text = mgf_path.read_text(encoding="utf-8", errors="replace")
        records = parse_mgf(text, source=f"gnps:{lib_id}")
        df = records_to_frame(records)
        n_rows = int(len(df))
        frames.append(df)
        fetched.append(
            {
                "library": lib_id,
                "url": info["url"],
                "bytes": int(info["bytes"]),
                "truncated": bool(info.get("truncated")),
                "reused": bool(info.get("reused")),
                "n_rows": n_rows,
                "mgf": mgf_path.name,
            }
        )
        print(f"parsed library={lib_id} rows={n_rows} (counts only)")
        if max_spectra and sum(len(f) for f in frames) >= max_spectra:
            capped = True
            cap_reason = f"max_spectra={max_spectra}"
            break

    merged = merge_library_frames(frames)
    if max_spectra and len(merged) > max_spectra:
        merged = merged.iloc[:max_spectra].copy()
        capped = True
        cap_reason = cap_reason or f"max_spectra={max_spectra}"

    _write_tables(merged, parquet_path, csv_path)
    n_smiles = int(merged["smiles"].astype(str).str.strip().ne("").sum()) if not merged.empty else 0
    n_mz = int(merged["precursor_mz"].notna().sum()) if not merged.empty else 0
    n_adduct = (
        int(merged["adduct"].astype(str).str.strip().ne("").sum()) if not merged.empty else 0
    )
    n_peaks = 0
    if not merged.empty and "peaks" in merged.columns:
        n_peaks = int(
            merged["peaks"].map(
                lambda p: 0 if p is None or (isinstance(p, float) and p != p) else len(p)
            ).gt(0).sum()
        )
    parquet_bytes = int(parquet_path.stat().st_size) if parquet_path.exists() else 0
    meta = {
        "source": "GNPS public spectral library",
        "libraries": [row["library"] for row in fetched],
        "library": fetched[0]["library"] if fetched else DEFAULT_GNPS_LIBRARY,
        "slices": fetched,
        "skipped": skipped,
        "url": GNPS_MGF_URL,
        "docs": GNPS_DOCS_URL,
        "catalog": GNPS_CATALOG_URL,
        "license_note": (
            "GNPS-native contributions default to CC0. This fetcher defaults to "
            "libraries with type=GNPS in the public catalog (not IMPORT, not NIST, "
            "not GNPS-LIBRARY / ALL_GNPS). Freely public and equally accessible. "
            "Not competition train/test."
        ),
        "skip_libraries": sorted(SKIP_GNPS_LIBRARIES),
        "default_slices": list(DEFAULT_GNPS_SLICES),
        "n_rows": int(len(merged)),
        "n_with_smiles": n_smiles,
        "n_with_precursor_mz": n_mz,
        "n_with_adduct": n_adduct,
        "n_with_peaks": n_peaks,
        "parquet_bytes": parquet_bytes,
        "columns": list(merged.columns),
        "capped": capped,
        "cap_reason": cap_reason,
        "elapsed_sec": round(time.monotonic() - t0, 1),
        "larger_dump_later": (
            "python scripts/fetch_public_library.py --library GNPS-LIBRARY "
            "--max-bytes 200000000 --max-spectra 50000 --time-budget-sec 900"
        ),
        "parquet": parquet_path.name,
        "csv": csv_path.name,
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(
        f"wrote {parquet_path.name} rows={meta['n_rows']} bytes={parquet_bytes} "
        f"smiles={n_smiles} precursor_mz={n_mz} adduct={n_adduct} peaks={n_peaks} "
        f"libraries={meta['libraries']} capped={capped} cap_reason={cap_reason!r}"
    )
    print(f"kaggle_attach_later={parquet_path.as_posix()} internet_off_notebook=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
