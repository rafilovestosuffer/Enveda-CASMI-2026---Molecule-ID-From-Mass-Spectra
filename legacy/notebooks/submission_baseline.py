"""First valid 9h scoring script: ranked SMILES CSV, internet off.

Looks for competition parquet under the Enveda CASMI slug on /kaggle/input,
then data/raw, then tests/fixtures/casmi_like. Also loads an attached public
library (parquet/csv/mgf) from /kaggle/input or data/external when the train
path is not a local fixture.

Builds the precursor m/z (+ adduct) **index once** from the concatenated
library (`src/library_index.py`), then predicts one 25-list per test
`molecule_id`. Peak arrays are stored once on the index (do not keep a
second copy of giant peak lists). Empty / missing library still writes a
valid CSV (≤25 guesses / id). Missing peak columns do not crash.

When MS2 peak columns exist (`ms2_mzs` + `ms2_normalized_intensities`, or
`peaks`), exact library MS2 hits (high modified cosine) stay first. Remaining
slots use weighted fusion from `config.yaml` (`ranking.fusion`): spectral
sim, formula agree, fingerprint Tanimoto, precursor delta. CSI:FingerID-lite
still gathers formula-matched library SMILES, a looser mz window, and a
formula-isomer structure index when attached
(`data/external/formula_isomers.parquet` or `/kaggle/input`). After join,
attach `public_library.parquet` + `formula_isomers.parquet` as one Kaggle
dataset (do not upload from this repo unless the snapshot is clearly
public-only). Missing index does not crash. Still ≤25 unique SMILES.
Without peaks, fall back to precursor + formula. Empty / missing library
still writes a valid CSV. Never uses test labels.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

KAGGLE_WORKING = Path("/kaggle/working")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legacy.baseline import PAD_SMILES, LibraryRanker, format_cell, rank_queries  # noqa: E402
from src.io_utils import (  # noqa: E402
    discover_columns,
    find_train,
    is_kaggle,
    load_config,
    load_query_features,
    sample_submission_ids,
    submission_template_columns,
    write_submission,
)
from legacy.public_library import concat_libraries, library_frames_for_notebook  # noqa: E402
from legacy.structure_index import load_structure_index_for_notebook  # noqa: E402


def output_path() -> Path:
    if KAGGLE_WORKING.exists():
        return KAGGLE_WORKING / "submission.csv"
    local_dir = ROOT / "submissions"
    local_dir.mkdir(parents=True, exist_ok=True)
    return local_dir / "submission.csv"


def ranked_from_libraries(
    queries: pd.DataFrame,
    library_frames: list[pd.DataFrame] | None,
    cfg: dict,
    k: int,
    query_id: str,
    extra_smiles: list[str] | None = None,
    structure_index=None,
) -> pd.DataFrame:
    """Rank from any mix of train + public library frames. Empty → pad, never crash.

    Fingerprint fill runs inside LibraryRanker when library MS2 identity is
    weak (or to complete leftover slots). ``structure_index`` is the
    formula→isomer snapshot (ChEBI); ``extra_smiles`` is an optional extra
    list. Missing index is fine (library SMILES only, no web).
    """
    library = concat_libraries(library_frames or [], cfg) if library_frames else None
    if library is None or library.empty:
        return rank_queries(
            queries, None, query_id_col=str(query_id), library_smiles_col=None, k=k
        )
    try:
        ranker = LibraryRanker(
            k=k, config=cfg, extra_smiles=extra_smiles, structure_index=structure_index
        )
        ranker.fit(library)
        del library
        return ranker.predict(queries)
    except (ValueError, RuntimeError):
        return rank_queries(
            queries, None, query_id_col=str(query_id), library_smiles_col=None, k=k
        )


def _align_to_sample(ranked: pd.DataFrame, id_col: str, smiles_col: str, k: int) -> pd.DataFrame:
    sample_ids = sample_submission_ids(ROOT, id_col=id_col)
    if not sample_ids:
        return ranked
    work = ranked.copy()
    if id_col not in work.columns:
        work = work.rename(columns={work.columns[0]: id_col})
    work[id_col] = work[id_col].astype(str)
    by_id = dict(zip(work[id_col].tolist(), work[smiles_col].tolist()))
    pad = format_cell([PAD_SMILES], k=k)
    return pd.DataFrame({id_col: [str(mid) for mid in sample_ids], smiles_col: [by_id.get(str(mid), pad) for mid in sample_ids]})


def main() -> Path:
    cfg = load_config(ROOT)
    k = int(cfg.get("k") or 25)
    queries = load_query_features(ROOT, cfg)
    id_col, smiles_col = submission_template_columns(ROOT)
    qcols = discover_columns(queries, cfg)
    query_id = qcols["id"] or (id_col if id_col in queries.columns else str(queries.columns[0]))

    train_path = find_train(ROOT)
    frames = library_frames_for_notebook(ROOT, cfg, train_path=train_path)
    use_external = train_path is None or "fixtures" not in train_path.parts
    structure_index = load_structure_index_for_notebook(ROOT) if use_external else None
    ranked = ranked_from_libraries(
        queries, frames, cfg, k, str(query_id), structure_index=structure_index
    )

    ranked = ranked.rename(columns={str(query_id): id_col, "smiles": smiles_col})
    ranked = _align_to_sample(ranked, id_col, smiles_col, k=k)
    out = output_path()
    write_submission(ranked, out, id_col, smiles_col)
    cwd_copy = Path("submission.csv")
    if cwd_copy.resolve() != out.resolve():
        write_submission(ranked, cwd_copy, id_col, smiles_col)
    print(
        f"wrote {out} rows={len(ranked)} train={train_path} "
        f"kaggle={is_kaggle()} internet_off_assumption=true "
        f"library_index=once peaks_stored_once=true fingerprint_fill=true "
        f"structure_index={'present' if structure_index else 'missing'} "
        f"structure_compounds={structure_index.n_compounds if structure_index else 0} "
        f"structure_formulas={structure_index.n_formulas if structure_index else 0}"
    )
    return out


if __name__ == "__main__":
    main()
