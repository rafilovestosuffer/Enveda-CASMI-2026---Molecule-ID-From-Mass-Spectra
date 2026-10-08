import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("train_s1", ROOT / "EXP" / "EXP002" / "pc_ranker" / "train_s1.py")
s1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s1)

SMI = ["CCO", "CCN", "CCC", "c1ccccc1O", "CC(=O)O", "OCC(O)CO", "CCOC", "CN", "CCCl", "c1ccncc1"]


def _groups(tmp: Path, n=120, seed=0):
    rng = np.random.default_rng(seed)
    rows, meta = [], []
    for g in range(n):
        mid = f"g{g}"
        k = 12
        t = int(rng.integers(0, k)) if g % 6 else -1          # every 6th group has no truth in its rows
        for i in range(k):
            truth = i == t
            # planted signal: truth has the NPAtlas bit and moderate popularity; fz is noise
            rows.append(dict(mid=mid, key=f"{mid}k{i}", smiles=SMI[i % len(SMI)], ik14=f"{mid}i{i}", is_truth=truth,
                             fz=float(rng.normal()), fz_rank=i, part=float(rng.normal()),
                             lsid=float(rng.uniform(0, 3)) + (1.0 if truth else 0.0), lpmid=float(rng.uniform(0, 2)),
                             lpatent=float(rng.uniform(0, 2)), npbits=4 if truth else int(rng.integers(0, 2)),
                             has_cid=True))
        meta.append(dict(mid=mid, fz_mean=0.0, fz_std=1.0, best_pool_fz=0.5, n_window=500, n_short=300,
                         truth_in_window=t >= 0, truth_in_short=t >= 0))
    pd.DataFrame(rows).to_parquet(tmp / "pc_groups_0.parquet", index=False)
    pd.DataFrame(meta).to_parquet(tmp / "pc_groups_0_meta.parquet", index=False)


def test_s1_learns_planted_signal_and_counts_absent_as_zero(tmp_path: Path):
    _groups(tmp_path)
    out = tmp_path / "s1"
    assert s1.main(["--groups", str(tmp_path), "--out", str(out), "--seeds", "0", "--folds", "3"]) == 0
    rep = json.loads((out / "report.json").read_text())
    assert rep["n_groups"] == 120 and rep["groups_truth_in_rows"] == 100
    assert rep["s1_mean_over_seeds_mrr25"] <= 100 / 120 + 1e-9        # absent groups score 0
    assert rep["s1_mean_over_seeds_mrr25"] > rep["baseline_mrr25"] + 0.1
    assert rep["delta_mean_ci"][1] > 0
