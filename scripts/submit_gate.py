"""Submission gate: unfrozen CV, CV↑/own-LB↓, daily slots. Never submits."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.io_utils import load_config  # noqa: E402

try:
    from scripts.kaggle_ops import COMP, prepare_submit_command
except Exception:  # imported as a loose script
    COMP = "enveda-CASMI26-molecule-id-mass-spectra"

    def prepare_submit_command(path: Path, message: str) -> str:
        return (
            "kaggle competitions submit "
            f'-c {COMP} -f "{path}" -m "{message}"'
        )


class GateResult:
    def __init__(self, ok: bool, reasons: list[str], command: str) -> None:
        self.ok = ok
        self.reasons = reasons
        self.command = command


def frozen_marker(root: Path) -> Path:
    cfg = load_config(root)
    rel = (cfg.get("paths") or {}).get("frozen_marker") or "splits/FROZEN"
    return root / rel


def exp_summary_path(root: Path) -> Path:
    cfg = load_config(root)
    rel = (cfg.get("paths") or {}).get("exp_summary") or "EXP_SUMMARY.md"
    return root / rel


def daily_limit(root: Path) -> int:
    cfg = load_config(root)
    return int(cfg.get("daily_submit_limit") or 5)


def parse_exp_summary(text: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("|")]
    header = None
    for ln in lines:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if header is None:
            header = [c.lower().replace(" ", "_") for c in cells]
            continue
        if all(set(c) <= set("-:") for c in cells):
            continue
        row = {header[i]: cells[i] if i < len(cells) else "" for i in range(len(header))}
        rows.append(row)
    return rows


def _as_float(value: str | None) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text in {"-", "na", "n/a", "nan", "todo", "tbd"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def cv_up_own_lb_down(rows: list[dict[str, str]]) -> list[str]:
    """Flag keep-rows where local CV rose while own public score fell vs prior keep."""
    flags: list[str] = []
    prev_cv = None
    prev_lb = None
    prev_name = None
    for row in rows:
        name = row.get("experiment") or row.get("exp") or "?"
        verdict = (row.get("keep_or_kill") or "").lower()
        cv = _as_float(row.get("local_mrr25") or row.get("local_mrr@25"))
        lb = _as_float(row.get("own_public_score") or row.get("own_public"))
        if cv is None or lb is None:
            continue
        if prev_cv is not None and prev_lb is not None and cv > prev_cv and lb < prev_lb:
            flags.append(
                f"{name}: local MRR@25 {prev_cv}→{cv} while own public {prev_lb}→{lb}"
                + (f" (vs {prev_name})" if prev_name else "")
            )
        if "kill" not in verdict:
            prev_cv, prev_lb, prev_name = cv, lb, name
    return flags


def evaluate_gate(
    root: Path,
    pred_file: Path,
    message: str,
    submissions_today: int | None = None,
    limit: int | None = None,
) -> GateResult:
    reasons: list[str] = []
    marker = frozen_marker(root)
    if not marker.exists():
        reasons.append(
            f"CV is not frozen (missing {marker.as_posix()}). "
            "Rafi must audit splits/cv_v1.json then: python scripts/freeze_cv.py --confirm"
        )
    summary = exp_summary_path(root)
    if summary.exists():
        rows = parse_exp_summary(summary.read_text(encoding="utf-8"))
        flags = cv_up_own_lb_down(rows)
        if flags:
            reasons.append(
                "CV↑ / own-public↓ pattern (overfit trap): " + "; ".join(flags)
            )
    cap = daily_limit(root) if limit is None else limit
    if submissions_today is not None and submissions_today >= cap:
        reasons.append(
            f"daily slot budget exhausted ({submissions_today} >= {cap}). Do not submit."
        )
    cmd = prepare_submit_command(pred_file, message)
    return GateResult(ok=not reasons, reasons=reasons, command=cmd)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Refuse unfrozen CV, CV↑/own-LB↓, and over-budget submits. Never submits."
    )
    parser.add_argument("--file", required=True, type=Path)
    parser.add_argument("--message", required=True)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--submissions-today",
        type=int,
        default=None,
        help="Override. If omitted, slots are not live-counted (own-submissions is separate).",
    )
    args = parser.parse_args(argv)
    if not args.file.exists():
        print(f"file not found: {args.file}", file=sys.stderr)
        return 2
    result = evaluate_gate(
        args.root,
        args.file,
        args.message,
        submissions_today=args.submissions_today,
    )
    if result.ok:
        print("GATE PASS. This script still will not submit. Rafi-only CLI:")
        print(result.command)
        return 0
    print("GATE REFUSE:")
    for reason in result.reasons:
        print(f"- {reason}")
    print("Command is NOT authorized:")
    print(result.command)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
