from scripts.mix_from_calibration import fit


def _p(name, pub, lib, nos, dbd):
    return dict(name=name, public=pub, harness=dict(lib=lib, nospec=nos, dbdrop=dbd))


def test_recovers_mix_and_slope():
    w = dict(lib=0.2, nospec=0.3, dbdrop=0.5)
    s = 0.8
    ref = _p("ref", 0.433, 0.9, 0.5, 0.3)
    deltas = [(0.05, -0.02, 0.0), (0.0, 0.2, 0.01), (-0.01, 0.0, 0.15), (0.03, 0.05, -0.04)]
    pairs = [ref] + [_p(f"v{i}", 0.433 + s * (w["lib"] * a + w["nospec"] * b + w["dbdrop"] * c),
                        0.9 + a, 0.5 + b, 0.3 + c) for i, (a, b, c) in enumerate(deltas)]
    r = fit(pairs)
    assert r["status"] == "ok"
    assert abs(r["slope"] - s) < 0.05
    for k, v in w.items():
        assert abs(r["mix"][k] - v) < 0.05
    assert r["rmse"] < 1e-3


def test_underdetermined_with_one_pair():
    r = fit([_p("ref", 0.433, 0.9, 0.5, 0.3), _p("a", 0.44, 0.9, 0.6, 0.3)])
    assert r["status"] == "underdetermined"
