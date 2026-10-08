"""Write splits/cv_v1.json as a PROPOSED freeze. --confirm writes splits/FROZEN."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.cv import assert_no_key_leak, build_cv_payload  # noqa: E402
from src.io_utils import (  # noqa: E402
    find_train,
    load_config,
    read_freeze_columns,
    write_json,
)


def freeze_markdown(payload: dict, confirmed: bool) -> str:
    status = "FROZEN" if confirmed else "PROPOSED FREEZE — awaiting Rafi audit"
    folds = payload.get("folds") or []
    lines = [
        f"# CV freeze ({payload.get('version', 'cv_v1')})",
        "",
        f"**Status:** {status}",
        "",
        "The agent must not change this split. Gold-hunt eval is human-owned.",
        "",
        "## What was written",
        "",
        f"- Source: `{payload.get('source')}`",
        f"- Split unit: `{payload.get('split_unit')}` (never by row)",
        f"- Rows: {payload.get('n_rows')}  Molecules (InChIKey14): {payload.get('n_molecules')}",
        f"- Folds: {payload.get('n_folds')}  Seed: {payload.get('seed')}",
        f"- Novel-molecule holdout InChIKey14 count: {len(payload.get('novel_holdout_inchikey14') or [])}",
        f"- human_audited flag in JSON: `{payload.get('human_audited')}`",
        "",
        "## Fold sizes",
        "",
        "| fold | train ids | val ids | train keys | val keys |",
        "| --- | --- | --- | --- | --- |",
    ]
    for fold in folds:
        lines.append(
            f"| {fold['fold']} | {len(fold['train_ids'])} | {len(fold['val_ids'])} | "
            f"{len(fold['train_inchikey14'])} | {len(fold['val_inchikey14'])} |"
        )
    lines += [
        "",
        "## Rafi audit checklist (required before --confirm)",
        "",
        "- [ ] Same InChIKey14 never appears on both train and val of a fold",
        "- [ ] Duplicate rows of one molecule stay in one split unit",
        "- [ ] Novel holdout structures are absent from the library / train side",
        "- [ ] This is not a random row split",
        "- [ ] If the source is `synthetic_fixture`, redo freeze after the real train download",
        "",
        "## Confirm",
        "",
        "After the checklist is actually done:",
        "",
        "```",
        "python scripts/freeze_cv.py --confirm",
        "```",
        "",
        "That writes `splits/FROZEN`. `submit_gate.py` refuses submits until that marker exists.",
        "Do not ask the agent to treat a proposed split as frozen.",
        "",
    ]
    return "\n".join(lines) + "\n"


def resolve_train(root: Path) -> tuple[Path, str]:
    train = find_train(root)
    if train is not None and "fixtures" not in train.parts:
        return train, f"real_train:{train.as_posix()}"
    fixture = root / "tests" / "fixtures" / "synthetic_train.csv"
    if fixture.exists():
        return fixture, f"synthetic_fixture:{fixture.as_posix()}"
    raise FileNotFoundError(
        "No train table and no tests/fixtures/synthetic_train.csv. "
        "Accept rules, download data, or keep the fixture."
    )


def write_proposed(root: Path) -> Path:
    cfg = load_config(root)
    cv_cfg = cfg.get("cv") or {}
    train_path, source = resolve_train(root)
    print(f"freeze_load source={source}")
    df, cols = read_freeze_columns(train_path, cfg)
    print(
        f"freeze_columns rows={len(df)} cols={list(df.columns)} "
        f"id={cols.get('id')} smiles={cols.get('smiles')} "
        f"inchikey14={cols.get('inchikey14')}"
    )
    if cols["id"] is None and cols.get("inchikey14"):
        cols["id"] = cols["inchikey14"]
    if cols["id"] is None or cols["smiles"] is None:
        raise ValueError(
            f"cannot freeze CV without id+smiles columns. discovered={cols} "
            f"in {train_path}. Inspect the real header; do not guess."
        )
    payload = build_cv_payload(
        df,
        id_col=cols["id"],
        smiles_col=cols["smiles"],
        n_folds=int(cv_cfg.get("n_folds") or 5),
        novel_holdout_frac=float(cv_cfg.get("novel_holdout_frac") or 0.15),
        seed=int(cv_cfg.get("seed") or 17),
        source=source,
        inchikey14_col=cols.get("inchikey14"),
    )
    assert_no_key_leak(payload)
    json_path = root / ((cfg.get("paths") or {}).get("cv_json") or "splits/cv_v1.json")
    indent = None if int(payload.get("n_molecules") or 0) > 1000 else 2
    write_json(json_path, payload, indent=indent)
    md_path = root / "reports" / "cv_freeze.md"
    md_path.write_text(freeze_markdown(payload, confirmed=False), encoding="utf-8")
    print(f"wrote {json_path} status=PROPOSED_FREEZE")
    print(f"wrote {md_path}")
    print("Not frozen. Rafi must audit, then python scripts/freeze_cv.py --confirm")
    return json_path


def _refuse_non_real_confirm(payload: dict) -> None:
    source = str(payload.get("source") or "")
    if "synthetic_fixture" in source or "fixtures" in source:
        raise SystemExit(
            "REFUSED: will not --confirm a synthetic fixture freeze. "
            "Propose on real train.parquet first."
        )
    if not source.startswith("real_train:"):
        raise SystemExit(
            "REFUSED: --confirm requires source=real_train:... "
            f"got {source!r}"
        )


def confirm(root: Path) -> Path:
    cfg = load_config(root)
    json_path = root / ((cfg.get("paths") or {}).get("cv_json") or "splits/cv_v1.json")
    if not json_path.exists():
        raise FileNotFoundError("splits/cv_v1.json missing. Run freeze_cv.py without --confirm first.")
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    _refuse_non_real_confirm(payload)
    marker = root / ((cfg.get("paths") or {}).get("frozen_marker") or "splits/FROZEN")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    marker.write_text(
        f"FROZEN at {stamp} UTC\n"
        "Rafi confirms an audit of splits/cv_v1.json.\n"
        "Agent must not change this split.\n",
        encoding="utf-8",
    )
    payload["status"] = "FROZEN"
    payload["human_audited"] = True
    payload["frozen_at_utc"] = stamp
    indent = None if int(payload.get("n_molecules") or 0) > 1000 else 2
    write_json(json_path, payload, indent=indent)
    md_path = root / "reports" / "cv_freeze.md"
    md_path.write_text(freeze_markdown(payload, confirmed=True), encoding="utf-8")
    print(f"wrote {marker}")
    print("CV is marked frozen. Agent still must not edit the split.")
    return marker


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Propose or confirm the CV freeze.")
    parser.add_argument("--confirm", action="store_true", help="Write splits/FROZEN after Rafi's audit")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    if args.confirm:
        confirm(args.root)
        return 0
    write_proposed(args.root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
