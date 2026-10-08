import json
from pathlib import Path

import numpy as np

from scripts.test_mix import estimate, load_features, main

CLASSES = {  # (lib_max mean, pc_rel mean, s_top mean)
    "lib": (0.92, -300.0, 3.0),
    "nospec": (0.45, -100.0, 1.5),
    "dbdrop": (0.40, 400.0, 0.5),
}


def _dump(d: Path, kind: str, n: int, rng: np.random.Generator, start: int = 0) -> None:
    lm, rel, st = CLASSES[kind]
    base, pc = {}, {}
    for i in range(start, start + n):
        mid = f"m{i}"
        s0 = rng.normal(st, 0.3)
        base[mid] = [["C"] * 3, ["K"] * 3, float(np.clip(rng.normal(lm, 0.05), 0, 1)),
                     [s0, s0 - abs(rng.normal(0.5, 0.2)), s0 - 1.0], ["CH4"] * 3, [0, 1, 2]]
        bp = 200.0
        pc[mid] = {"pc": ["C"], "pc_fz": [bp + rng.normal(rel, 60)], "pc_keys": ["K"], "fz_top": None,
                   "best_pool_fz": bp, "target": 0.0}
    d.mkdir(parents=True, exist_ok=True)
    (d / "base.json").write_text(json.dumps(base))
    (d / "pc.json").write_text(json.dumps(pc))


def _target(d: Path, mix: dict, n: int, rng) -> None:
    base, pc = {}, {}
    start = 0
    for kind, w in mix.items():
        sub = d.parent / f"_t_{kind}"
        _dump(sub, kind, int(round(w * n)), rng, start)
        base.update(json.loads((sub / "base.json").read_text()))
        pc.update(json.loads((sub / "pc.json").read_text()))
        start += int(round(w * n))
    d.mkdir(parents=True, exist_ok=True)
    (d / "base.json").write_text(json.dumps(base))
    (d / "pc.json").write_text(json.dumps(pc))


def test_recovers_known_mix(tmp_path: Path):
    rng = np.random.default_rng(3)
    for k in CLASSES:
        _dump(tmp_path / k, k, 250, rng)
    truth = {"lib": 0.2, "nospec": 0.4, "dbdrop": 0.4}
    _target(tmp_path / "test", truth, 400, rng)
    refs = {k: load_features(tmp_path / k) for k in CLASSES}
    res = estimate(refs, load_features(tmp_path / "test"), n_boot=20)
    for est in ("nnls", "em"):
        for k, w in truth.items():
            assert abs(res["estimators"][est][k]["w"] - w) < 0.08, (est, k, res["estimators"][est][k])
    assert res["agree"]
    assert abs(sum(res["mix"].values()) - 1.0) < 1e-3


def test_cli_writes_reports_and_never_needs_labels(tmp_path: Path):
    rng = np.random.default_rng(5)
    for k in CLASSES:
        _dump(tmp_path / k, k, 80, rng)
    _target(tmp_path / "test", {"lib": 0.5, "nospec": 0.25, "dbdrop": 0.25}, 120, rng)
    assert not (tmp_path / "test" / "val_labels.csv").exists()
    out, md = tmp_path / "mix.json", tmp_path / "mix.md"
    rc = main([f"--ref={k}={tmp_path / k}" for k in CLASSES]
              + ["--target", str(tmp_path / "test"), "--boot", "5", "--out", str(out), "--md", str(md)])
    assert rc == 0
    res = json.loads(out.read_text())
    assert set(res["mix"]) == set(CLASSES)
    assert "Not a leaderboard score" in md.read_text()


def test_missing_pool_fz_caps_rel(tmp_path: Path):
    d = tmp_path / "x"
    d.mkdir()
    (d / "base.json").write_text(json.dumps({"a": [["C"], ["K"], 0.3, [1.0], ["CH4"], [0]]}))
    (d / "pc.json").write_text(json.dumps({"a": {"pc": ["C"], "pc_fz": [5.0], "pc_keys": ["K"], "fz_top": None,
                                                  "best_pool_fz": None}}))
    f = load_features(d)
    assert f.shape == (1, 5)
    assert f[0, 3] == 2000.0
    assert np.isnan(f[0, 2])
