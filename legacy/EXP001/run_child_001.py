"""EXP001 child-001: library precursor-NN on synthetic tables. No public LB."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from legacy.baseline import LibraryRanker
from src.io_utils import read_ranking_table, read_table, write_json
from src.metric import mrr_at_k, parse_ranked_smiles

HERE = Path(__file__).resolve().parent
FIXTURE = ROOT / "tests" / "fixtures" / "casmi_like"
CSV_TRAIN = ROOT / "tests" / "fixtures" / "synthetic_train.csv"
CV_JSON = ROOT / "splits" / "cv_v1.json"


def _ensure_fixture() -> None:
    if not (FIXTURE / "train.parquet").exists():
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "casmi_like_build", FIXTURE / "build.py"
        )
        mod = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(mod)
        mod.build(FIXTURE)


def in_library_mrr() -> tuple[float, int]:
    train = read_ranking_table(FIXTURE / "train.parquet", role="library")
    test = read_ranking_table(FIXTURE / "test.parquet", role="query")
    labels = read_table(FIXTURE / "labels.csv").rename(columns={"smiles": "true_smiles"})
    pred = LibraryRanker(k=25).fit(train).predict(test)
    merged = labels.merge(pred, on="molecule_id")
    pred_lists = [parse_ranked_smiles(x, k=25) for x in merged["smiles"]]
    score = mrr_at_k(pred_lists, merged["true_smiles"].tolist(), k=25)
    return float(score), int(len(merged))


def oof_novel_mrr() -> tuple[float, int]:
    """Molecule-level OOF on the proposed synthetic freeze. Val structures are held out."""
    payload = json.loads(CV_JSON.read_text(encoding="utf-8"))
    train_df = read_table(CSV_TRAIN)
    scores: list[float] = []
    n = 0
    for fold in payload["folds"]:
        tr_ids = set(fold["train_ids"])
        va_ids = list(fold["val_ids"])
        lib = train_df[train_df["molecule_id"].astype(str).isin(tr_ids)]
        val = train_df[train_df["molecule_id"].astype(str).isin(va_ids)].copy()
        true = val[["molecule_id", "smiles"]].drop_duplicates("molecule_id")
        queries = val.drop(columns=["smiles"])
        pred = LibraryRanker(k=25).fit(lib).predict(queries)
        merged = true.rename(columns={"smiles": "true_smiles"}).merge(pred, on="molecule_id")
        pred_lists = [parse_ranked_smiles(x, k=25) for x in merged["smiles"]]
        scores.append(mrr_at_k(pred_lists, merged["true_smiles"].tolist(), k=25))
        n += len(merged)
    return float(sum(scores) / len(scores)), n


def main() -> Path:
    _ensure_fixture()
    in_lib, n_in = in_library_mrr()
    oof, n_oof = oof_novel_mrr()
    result = {
        "parent": "EXP001",
        "child": "child-001",
        "experiment_name": "expA00_library_precursor_nn",
        "directed_by": "agent",
        "solid_or_explosive": "solid",
        "model": "library_precursor_nn",
        "k": 25,
        "uses_test_labels": False,
        "real_train_downloaded": False,
        "user_has_entered": False,
        "local_mrr25_in_library_synthetic": in_lib,
        "local_mrr25_oof_novel_holdout_synthetic": oof,
        "n_in_library_queries": n_in,
        "n_oof_val_rows": n_oof,
        "own_public_score": None,
        "h02_denovo_status": "not-yet-run",
        "notes": (
            "In-library MRR is the class-1 ceiling of precursor-mass NN on a "
            "synthetic parquet that mirrors the Data-page columns. OOF is the "
            "proposed InChIKey14 freeze on the older CSV fixture, where val "
            "structures are absent from the library (novel-molecule slice). "
            "No public leaderboard number. Explosive H02 de novo is not run."
        ),
    }
    out = HERE / "result.json"
    write_json(out, result)
    print(f"wrote {out}")
    print(f"in_library_mrr25={in_lib:.6f} oof_novel_mrr25={oof:.6f}")
    return out


if __name__ == "__main__":
    main()
