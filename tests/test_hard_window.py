import numpy as np

from EXP.EXP002.hard_window import window_negatives


def test_window_negatives_stay_inside_10_ppm():
    pmass = np.array([100.0, 100.0004, 100.0008, 200.0])
    out = window_negatives(pmass, np.array([0]), k=2, rng=np.random.default_rng(0))
    assert out.shape == (1, 2)
    assert set(out[0].tolist()) == {1, 2}


def test_window_negatives_fall_back_when_the_window_is_empty():
    pmass = np.array([100.0, 200.0, 300.0])
    out = window_negatives(pmass, np.array([0]), k=2, rng=np.random.default_rng(1))
    assert out.shape == (1, 2)
    assert 0 not in out[0]
    assert set(out[0].tolist()) <= {1, 2}
