from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_repo_layout_exists():
    assert (ROOT / "src" / "metric.py").exists()
    assert (ROOT / "scripts" / "submit_gate.py").exists()
