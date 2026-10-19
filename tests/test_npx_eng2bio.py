"""NPX eng2bio mask: engine-2 audit (no drop), purge-violation rule, subset scoring, safe unpickling, builder anchors."""
import importlib.util
import json
import pickle
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import npx_eng2bio as E2  # noqa: E402
import npx_validation as NV  # noqa: E402

KDIR = ROOT / "EXP/EXP002/kernels"


def _builder():
    spec = importlib.util.spec_from_file_location("bnk", ROOT / "EXP/EXP002/patches/build_npx_kernel.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_masks_tuple_unchanged_and_eng2bio_separate():
    assert NV.MASKS == ("lib", "nospec", "dbdrop")       # panel gate and default builds stay three masks
    assert E2.MASK not in NV.MASKS and E2.TRAIN_MASK == "nospec"


def test_engine2_audit_keeps_every_row_and_counts_truth(tmp_path):
    truth = NV.TruthSets.from_smiles(["Oc1ccccn1", "CC(=O)O"])
    tj = tmp_path / "truth.json"
    truth.to_json(tj)
    smiles = np.array(["O=c1cccc[nH]1", "CCO", "CCC(=O)O", "CC(=O)[O-]", "c1ccccc1"], object)
    pool = dict(fp=np.zeros((5, 3)), mass=np.arange(5.0), keys=np.array(list("abcde"), object), smiles=smiles)
    pool["k2i"] = pd.Series(np.arange(5), index=pool["keys"])
    audit, keys = tmp_path / "a.json", tmp_path / "k.json"
    P = E2.wrap_eng_build_pool_audit(lambda L, w: pool, str(tj), str(audit), str(keys))(None, 1)
    assert P is pool and len(P["smiles"]) == 5                      # nothing filtered
    a = json.loads(audit.read_text())
    assert a["dropped_rows"] == 0 and a["truth_rows_present"] == 2 and a["truth_identities_present"] == 2
    assert len(json.loads(keys.read_text())) == 2


def test_dbdrop_wrapper_would_drop_the_same_rows(tmp_path):
    """Same matcher as dbdrop: what eng2bio keeps is exactly what dbdrop removes."""
    truth = NV.TruthSets.from_smiles(["Oc1ccccn1"])
    tj = tmp_path / "t.json"
    truth.to_json(tj)
    smiles = np.array(["O=c1cccc[nH]1", "CCO"], object)
    pool = dict(keys=np.array(["a", "b"], object), smiles=smiles, mass=np.array([1.0, 2.0]))
    pool["k2i"] = pd.Series([0, 1], index=pool["keys"])
    dropped = NV.wrap_eng_build_pool(lambda L, w: dict(pool), str(tj))(None, 1)
    assert list(dropped["smiles"]) == ["CCO"]


def test_violations_ignore_engine2_and_pubchem():
    v = E2.violations(dict(base_pool=0, engine2=9, pubchem=4, dreams_tail=0, base_generated=2))
    assert v == dict(base_pool=0, dreams_tail=0) and not any(v.values())
    assert E2.violations(dict(base_pool=1))["base_pool"] == 1


def test_subset_scores_restrict_population():
    lists = {"c020": {"m1": ["A", "T1"], "m2": ["T2"], "m3": ["X"]}, "c009": {"m1": ["T1"], "m2": ["X"], "m3": ["X"]}}
    truth = {"m1": "T1", "m2": "T2", "m3": "T3"}
    scores, paired = E2.subset_scores(lists, truth, lambda s: s, {"m1", "m2"})
    assert scores["c020"]["n"] == 2 and scores["c020"]["mrr"] == pytest.approx(0.75)
    assert scores["c009"]["mrr"] == pytest.approx(0.5)
    assert paired["c009_vs_c020"] == dict(delta=pytest.approx(-0.25), wins=1, losses=1)


def test_safe_unpickler_blocks_code(tmp_path):
    good = tmp_path / "g.pkl"
    pickle.dump(dict(keys=np.array(["A"], object), smiles=np.array(["CCO"], object), nbits=1), good.open("wb"))
    assert E2._SafeUnpickler(good.open("rb")).load()["nbits"] == 1
    bad = tmp_path / "b.pkl"
    pickle.dump(dict(f=pd.DataFrame()), bad.open("wb"))
    with pytest.raises(pickle.UnpicklingError):
        E2._SafeUnpickler(bad.open("rb")).load()


def test_eng_runner_patch_once(tmp_path):
    p = tmp_path / "eng_runner.py"
    p.write_text("import os, sys\ndef main():\n" + NV.ENG_ANCHOR + "    pass\n")
    E2.patch_eng_runner_file(p)
    compile(p.read_text(), "r", "exec")
    assert "NPX_E2_TRUTH_JSON" in p.read_text() and "NPX_TRUTH_JSON'" not in p.read_text()
    with pytest.raises(ValueError):
        E2.patch_eng_runner_file(p)


def test_builder_eng2bio_anchors_hit_once():
    b = _builder()
    val = b.VAL_CELL
    for old, new in b.E2_VAL:
        val = b.replace_once(val, old, new)
    compile(val.replace("__MASK__", "'eng2bio'").replace("__SMOKE__", "True").replace("__EXPECT__", "{}")
            .replace("__BLOBS__", "{}").replace("__BUILD__", "{}"), "val", "exec")


@pytest.mark.skipif(not (KDIR / "npx_eng2bio" / "kernel-metadata.json").is_file(), reason="eng2bio kernel not built")
def test_built_eng2bio_kernel():
    meta = json.loads((KDIR / "npx_eng2bio" / "kernel-metadata.json").read_text(encoding="utf-8"))
    nb = json.loads((KDIR / "npx_eng2bio" / meta["code_file"]).read_text(encoding="utf-8"))
    assert meta["id"] == "rafiurrahman01/enveda-exp002-npx-eng2bio" and not meta["enable_internet"]
    src = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"e2_{i}", "exec")
    assert "NPX_MASK, NPX_SMOKE = 'eng2bio'," in src
    assert "E2.setup(" in src and "E2.finalize(" in src and "E2.patch_eng_runner_file(" in src
    assert "NPX.patch_eng_runner_file(" not in src                 # dbdrop engine-2 filter never wired
    assert src.count("NPX_MASK == 'eng2bio'") >= 4
    exp = eval(src.split("NPX_EXPECT = ", 1)[1].split("\n", 1)[0].split("   #")[0])
    for k in ("train_rows_dropped", "engine1_pool_dropped_rows", "engine1_absent_keys", "engine2_db_identities"):
        assert isinstance(exp["eng2bio"][k], int)
    blobs = eval(src.split("NPX_CODE_BLOBS = ", 1)[1].split("\n", 1)[0].split("   #")[0])
    assert NV.unblob(blobs["npx_eng2bio.py"]) == (ROOT / "EXP/EXP002/harness/npx_eng2bio.py").read_text(encoding="utf-8")
