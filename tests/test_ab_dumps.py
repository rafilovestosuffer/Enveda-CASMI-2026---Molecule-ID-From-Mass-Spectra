import json
from pathlib import Path

import pandas as pd

from scripts.ab_dumps import main

CAF = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"
DEC = "CCO"


def _dump(d: Path, truth_first: bool) -> Path:
    st = d / "stage_cache"
    st.mkdir(parents=True)
    order = [CAF, DEC] if truth_first else [DEC, CAF]
    base = {"m1": [order, ["k0", "k1"], 0.0, [2.0, 1.0], ["F", "F"], [0, 1]]}
    (st / "base.json").write_text(json.dumps(base))
    (st / "meta.json").write_text(json.dumps({"mol_order": ["m1"], "sample_ids": ["m1"]}))
    pd.DataFrame({"molecule_id": ["m1"], "smiles": [CAF]}).to_csv(st / "val_labels.csv", index=False)
    return st


def test_ab_paired_delta(tmp_path: Path):
    a = _dump(tmp_path / "a", truth_first=False)
    b = _dump(tmp_path / "b", truth_first=True)
    v = tmp_path / "v.json"
    v.write_text(json.dumps([{"name": "x", "cfg": {}}]))
    out = tmp_path / "ab.json"
    assert main(["--a", str(a), "--b", str(b), "--variants", str(v), "--out", str(out)]) == 0
    r = json.loads(out.read_text())["rows"][0]
    assert r["a"] == 0.5 and r["b"] == 1.0 and r["b_minus_a"] == 0.5
