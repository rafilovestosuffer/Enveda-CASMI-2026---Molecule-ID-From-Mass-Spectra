"""submit_gate refuses unfrozen CV, CV↑/own-LB↓, and over-budget days. Never submits."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_gate():
    path = ROOT / "scripts" / "submit_gate.py"
    spec = importlib.util.spec_from_file_location("submit_gate", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["submit_gate"] = mod
    spec.loader.exec_module(mod)
    return mod


def load_ops():
    path = ROOT / "scripts" / "kaggle_ops.py"
    spec = importlib.util.spec_from_file_location("kaggle_ops", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["kaggle_ops"] = mod
    spec.loader.exec_module(mod)
    return mod


def _pred(tmp_path: Path) -> Path:
    path = tmp_path / "pred.csv"
    path.write_text("molecule_id,smiles\nq1,CCO\n", encoding="utf-8")
    return path


def test_refuse_without_frozen_marker(tmp_path: Path):
    gate = load_gate()
    pred = _pred(tmp_path)
    result = gate.evaluate_gate(tmp_path, pred, "baseline")
    assert result.ok is False
    assert any("not frozen" in r.lower() or "FROZEN" in r for r in result.reasons)
    assert "kaggle competitions submit" in result.command
    assert "enveda-CASMI26-molecule-id-mass-spectra" in result.command


def test_pass_when_frozen_and_empty_summary(tmp_path: Path):
    gate = load_gate()
    pred = _pred(tmp_path)
    (tmp_path / "splits").mkdir()
    (tmp_path / "splits" / "FROZEN").write_text("audited\n", encoding="utf-8")
    result = gate.evaluate_gate(tmp_path, pred, "baseline", submissions_today=0)
    assert result.ok is True
    assert result.reasons == []


def test_refuse_cv_up_own_lb_down(tmp_path: Path):
    gate = load_gate()
    pred = _pred(tmp_path)
    (tmp_path / "splits").mkdir()
    (tmp_path / "splits" / "FROZEN").write_text("audited\n", encoding="utf-8")
    (tmp_path / "EXP_SUMMARY.md").write_text(
        """
| experiment | change | local_mrr25 | own_public_score | keep_or_kill | notes |
| --- | --- | --- | --- | --- | --- |
| expA00_base | nn | 0.10 | 0.20 | keep | |
| expA01_focal | focal loss | 0.30 | 0.05 | keep | trap |
""",
        encoding="utf-8",
    )
    result = gate.evaluate_gate(tmp_path, pred, "focal")
    assert result.ok is False
    assert any("CV" in r and "own-public" in r for r in result.reasons)


def test_refuse_over_daily_slots(tmp_path: Path):
    gate = load_gate()
    pred = _pred(tmp_path)
    (tmp_path / "splits").mkdir()
    (tmp_path / "splits" / "FROZEN").write_text("audited\n", encoding="utf-8")
    result = gate.evaluate_gate(
        tmp_path, pred, "baseline", submissions_today=5, limit=5
    )
    assert result.ok is False
    assert any("daily slot" in r.lower() for r in result.reasons)


def test_prepare_submit_does_not_contain_auto_execute_api():
    ops = load_ops()
    cmd = ops.prepare_submit_command(Path("submissions/foo.csv"), "msg")
    assert cmd.startswith("kaggle competitions submit")
    assert "submit" in cmd


def test_leaderboard_enveda_allowed():
    ops = load_ops()
    ops.refuse_leaderboard(["leaderboard"])
    ops.refuse_leaderboard(["leaderboard", "--csv"])
    ops.refuse_leaderboard(["leaderboard", "--download"])
    ops.refuse_leaderboard(
        ["competitions", "leaderboard", "-c", ops.COMP, "-v"]
    )
    cli = ops.leaderboard_cli(csv=True)
    assert cli[:4] == ["competitions", "leaderboard", "-c", ops.COMP]
    assert "-s" in cli
    assert "-v" in cli
    dl = ops.leaderboard_cli(download=True)
    assert "-d" in dl
    assert str(ops.ROOT / "reports") in dl


def test_leaderboard_other_contest_refused():
    ops = load_ops()
    for argv in (
        ["competitions", "leaderboard"],
        ["competitions", "leaderboard", "-c", "react-2026-datathon"],
        ["leaderboard", "-c", "some-other-contest"],
        ["competitions", "leaderboard", "--competition", "playground-series-s6e9"],
    ):
        try:
            ops.refuse_leaderboard(argv)
        except SystemExit as exc:
            assert exc.code == 2
        else:
            raise AssertionError(f"foreign/ambiguous leaderboard must be refused: {argv}")


def test_real_repo_gate_refuses_without_frozen(tmp_path: Path):
    gate = load_gate()
    pred = _pred(tmp_path)
    result = gate.evaluate_gate(ROOT, pred, "baseline")
    assert result.ok is False
    assert not (ROOT / "splits" / "FROZEN").exists()
    assert any("not frozen" in r.lower() or "FROZEN" in r for r in result.reasons)
