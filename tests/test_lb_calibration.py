import numpy as np

from scripts.lb_calibration import assess, spearman


def test_spearman_monotone_and_reversed() -> None:
    x = np.arange(6)
    assert spearman(x, x * 3 + 1) == 1.0
    assert spearman(x, -x) == -1.0


def test_spearman_ties() -> None:
    rho = spearman([1, 1, 2, 3], [1, 1, 3, 4])
    assert rho > 0.9


def test_assess_refuses_short_or_unmatched_pairs() -> None:
    pairs = [
        {"name": "a", "same_method": True, "harness": 0.1, "public_lb": 0.2},
        {"name": "b", "same_method": True, "harness": 0.2, "public_lb": 0.3},
        {"name": "panel", "same_method": False, "harness": 0.9, "public_lb": 0.4},
    ]
    result = assess(pairs)
    assert result["passes"] is False
    assert result["n"] == 2
    assert result["rho"] is None


def test_assess_passes_five_aligned_pairs() -> None:
    pairs = [
        {"name": str(i), "same_method": True, "harness": float(i), "public_lb": float(i) + 0.01}
        for i in range(5)
    ]
    result = assess(pairs)
    assert result["n"] == 5
    assert result["rho"] == 1.0
    assert result["sign_rate"] == 1.0
    assert result["slope"] == 1.0
    assert result["passes"] is True


def test_assess_rejects_reversed_signs() -> None:
    pairs = [
        {"name": str(i), "same_method": True, "harness": float(i), "public_lb": float(4 - i)}
        for i in range(5)
    ]
    result = assess(pairs)
    assert result["passes"] is False
    assert result["sign_rate"] == 0.0

