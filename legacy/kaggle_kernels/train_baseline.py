"""Kaggle kernel entry. Writes submission.csv with internet off.

Prefers the repo baseline (src/) when the dataset/repo is attached. Otherwise
falls back to a shape-only ranker so a kernel-only push still produces a CSV.
One row per molecule_id. Never submits. Never reads test labels.
"""

from __future__ import annotations

import sys
from pathlib import Path

KAGGLE_INPUT = Path("/kaggle/input")
KAGGLE_WORKING = Path("/kaggle/working")
HERE = Path(__file__).resolve().parent
ROOT_CANDIDATES = [
    HERE,
    HERE.parent,
    Path("/kaggle/input/enveda-casmi-src"),
    Path("."),
]
COMP_INPUT_DIRS = [
    KAGGLE_INPUT / "enveda-CASMI26-molecule-id-mass-spectra",
    KAGGLE_INPUT / "enveda-casmi26-molecule-id-mass-spectra",
]


def _materialize_src_bundle() -> None:
    """Kaggle dataset upload stores src/ and notebooks/ as zip files."""
    import shutil
    import zipfile

    src_root = KAGGLE_INPUT / "enveda-casmi-src"
    if not src_root.exists():
        return
    dest = (KAGGLE_WORKING / "_bundle") if KAGGLE_WORKING.exists() else (HERE / "_bundle")
    dest.mkdir(exist_ok=True)
    for zname in ("src.zip", "notebooks.zip"):
        zpath = src_root / zname
        if zpath.is_file():
            with zipfile.ZipFile(zpath) as zf:
                zf.extractall(dest)
    cfg = src_root / "config.yaml"
    if cfg.is_file():
        shutil.copy2(cfg, dest / "config.yaml")
    if (src_root / "src" / "baseline.py").exists():
        for name in ("src", "notebooks", "config.yaml"):
            src = src_root / name
            if src.exists():
                target = dest / name
                if src.is_dir():
                    if target.exists():
                        shutil.rmtree(target)
                    shutil.copytree(src, target)
                else:
                    shutil.copy2(src, target)
    if (dest / "src" / "baseline.py").exists() and dest not in ROOT_CANDIDATES:
        ROOT_CANDIDATES.insert(0, dest)


def _install_pinned_rdkit() -> None:
    """Internet is off. Install the attached manylinux wheel if rdkit is missing."""
    import subprocess

    try:
        import rdkit  # noqa: F401

        return
    except ModuleNotFoundError:
        pass
    wheel_dir = KAGGLE_INPUT / "enveda-casmi-wheels"
    if not wheel_dir.is_dir():
        return
    subprocess.check_call(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-index",
            "--find-links",
            str(wheel_dir),
            "rdkit==2026.3.3",
        ]
    )


def _add_repo() -> Path | None:
    _materialize_src_bundle()
    _install_pinned_rdkit()
    for root in ROOT_CANDIDATES:
        if (root / "src" / "baseline.py").exists():
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
            return root
    return None


def _search_roots() -> list[Path]:
    roots = list(COMP_INPUT_DIRS)
    if KAGGLE_INPUT.exists():
        roots.append(KAGGLE_INPUT)
        for child in sorted(KAGGLE_INPUT.iterdir()):
            if child.is_dir():
                roots.append(child)
    roots.extend(
        [
            HERE.parent / "data" / "raw",
            HERE.parent / "tests" / "fixtures" / "casmi_like",
            HERE.parent / "tests" / "fixtures",
            # After join: attach public_library.parquet + formula_isomers.parquet
            # as a Kaggle dataset (public GNPS + ChEBI snapshot only; no competition rows).
            HERE.parent / "data" / "external",
        ]
    )
    return roots


def _find_named(needles: tuple[str, ...]) -> Path | None:
    for folder in _search_roots():
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if not path.is_file():
                continue
            name = path.name.lower()
            if all(n in name for n in needles):
                return path
    return None


def _unique_molecule_ids_from_test(test_path: Path) -> list[str] | None:
    import pandas as pd

    suffix = test_path.suffix.lower()
    try:
        if suffix in {".parquet", ".pq"}:
            import pyarrow.parquet as pq

            names = [str(n) for n in pq.read_schema(test_path).names]
            id_col = "molecule_id" if "molecule_id" in names else names[0]
            df = pd.read_parquet(test_path, columns=[id_col])
        else:
            df = pd.read_csv(test_path, usecols=lambda c: True)
            id_col = "molecule_id" if "molecule_id" in df.columns else df.columns[0]
            df = df[[id_col]]
    except Exception:
        return None
    return df[id_col].astype(str).drop_duplicates().tolist()


def _fallback_submission() -> Path:
    import pandas as pd

    sample = _find_named(("sample", "submission"))
    test = _find_named(("test.parquet",)) or _find_named(("test",))
    out_dir = KAGGLE_WORKING if KAGGLE_WORKING.exists() else HERE.parent / "submissions"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "submission.csv"
    dummy = ";".join(["C"] * 25)
    if sample is not None:
        df = pd.read_csv(sample) if sample.suffix.lower() == ".csv" else pd.read_parquet(sample)
        id_col = df.columns[0]
        smi_col = df.columns[1] if len(df.columns) > 1 else "smiles"
        ids = df[id_col].astype(str).drop_duplicates().tolist()
        out_df = pd.DataFrame({id_col: ids, smi_col: dummy})
    elif test is not None:
        ids = _unique_molecule_ids_from_test(test)
        if not ids:
            ids = ["placeholder"]
        out_df = pd.DataFrame({"molecule_id": ids, "smiles": dummy})
    else:
        out_df = pd.DataFrame({"molecule_id": ["placeholder"], "smiles": [dummy]})
    out_df.to_csv(out, index=False)
    Path("submission.csv").write_text(out_df.to_csv(index=False), encoding="utf-8")
    print(f"wrote {out} fallback=shape_only rows={len(out_df)}")
    return out


if __name__ == "__main__":
    root = _add_repo()
    if root is not None:
        from notebooks.submission_baseline import main

        main()
    elif KAGGLE_INPUT.exists():
        raise SystemExit(
            "src/baseline.py is not in this kernel bundle. "
            "Refusing a shape-only submission.csv."
        )
    else:
        _fallback_submission()
