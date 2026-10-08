"""Precompute inchikey14 on a public library parquet (counts only)."""

from __future__ import annotations

import argparse
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def _pool_init(root: str) -> None:
    import sys

    if root not in sys.path:
        sys.path.insert(0, root)


def _key(smi: str) -> tuple[str, str]:
    from src.metric import smiles_to_inchikey14

    return smi, smiles_to_inchikey14(smi) or ""


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument(
        "--parquet",
        type=Path,
        default=ROOT / "data" / "external" / "gnps_scaled" / "public_library.parquet",
    )
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    path = args.parquet
    print(f"load {path}", flush=True)
    df = pd.read_parquet(path)
    smi_col = "normalized_smiles" if "normalized_smiles" in df.columns else "smiles"
    uniq = sorted(
        {
            str(s).strip()
            for s in df[smi_col].tolist()
            if s is not None and str(s).strip()
        }
    )
    print(f"unique_smiles={len(uniq)} rows={len(df)}", flush=True)
    t0 = time.monotonic()
    mapping: dict[str, str] = {}
    with ProcessPoolExecutor(
        max_workers=max(1, int(args.workers)),
        initializer=_pool_init,
        initargs=(str(ROOT),),
    ) as ex:
        futs = [ex.submit(_key, s) for s in uniq]
        done = 0
        for fut in as_completed(futs):
            smi, key = fut.result()
            mapping[smi] = key
            done += 1
            if done % 500 == 0 or done == len(uniq):
                print(
                    f"keys={done}/{len(uniq)} sec={time.monotonic() - t0:.1f}",
                    flush=True,
                )
    df = df.copy()
    df["inchikey14"] = df[smi_col].map(
        lambda s: mapping.get(str(s).strip() if s is not None else "", "")
    )
    df.to_parquet(path, index=False)
    n_ok = int((df["inchikey14"].astype(str).str.len() == 14).sum())
    n_uniq = int(df["inchikey14"].nunique())
    print(f"wrote {path} n_ok_keys={n_ok} uniq_keys={n_uniq}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
