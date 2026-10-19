"""NPX nospece2 mask (expA73): engine-2 pool addition of the held-out structures, builder anchors, ranking cells."""
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import npx_nospece2 as N2  # noqa: E402
import npx_validation as NV  # noqa: E402
import production_replay as PR  # noqa: E402

KDIR = ROOT / "EXP/EXP002/kernels"


def _builder():
    spec = importlib.util.spec_from_file_location("bnk2", ROOT / "EXP/EXP002/patches/build_npx_kernel.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _pool():
    smiles = np.array(["CCO", "CCCO", "c1ccccc1"], object)
    pool = dict(fp=np.arange(9, dtype=np.uint8).reshape(3, 3), mass=np.array([46.0, 60.0, 78.0]),
                keys=np.array(["a", "b", "c"], object), smiles=smiles)
    pool["k2i"] = pd.Series(np.arange(3), index=pool["keys"])
    return pool


def test_mask_is_separate_and_uses_nospec_purge():
    assert NV.MASKS == ("lib", "nospec", "dbdrop") and N2.MASK not in NV.MASKS and N2.TRAIN_MASK == "nospec"


def test_merge_pool_keeps_mass_order_and_rebuilds_k2i():
    out = N2.merge_pool(_pool(), [np.array([7, 7, 7], np.uint8)], [50.0], ["t"], ["CC(=O)O"])
    assert list(out["mass"]) == [46.0, 50.0, 60.0, 78.0]
    assert list(out["keys"]) == ["a", "t", "b", "c"] and list(out["smiles"])[1] == "CC(=O)O"
    assert int(out["k2i"]["t"]) == 1 and int(out["k2i"]["c"]) == 3
    assert out["fp"].shape == (4, 3) and list(out["fp"][1]) == [7, 7, 7]
    assert N2.merge_pool(_pool(), [], [], [], [])["keys"].tolist() == ["a", "b", "c"]


def test_wrapper_adds_only_missing_identities(tmp_path):
    truth = NV.TruthSets.from_smiles(["CCO", "CC(=O)O"])          # CCO already in the pool, acetic acid missing
    tj, aj, audit = tmp_path / "t.json", tmp_path / "a.json", tmp_path / "audit.json"
    truth.to_json(tj)
    aj.write_text(json.dumps([["CCO", "LFQSCWFLJHTTHZ"], ["CC(=O)O", "QTBSBXVTEAMEQO"]]))
    calls = []

    def fp_and_mass(s):
        calls.append(s)
        return np.array([1, 2, 3], np.uint8), 60.021

    E = SimpleNamespace(build_pool=lambda L, w: _pool(), fp_and_mass=fp_and_mass)
    P = N2.wrap_eng_build_pool_add(E, str(aj), str(tj), str(audit))(None, 1)
    assert calls == ["CC(=O)O"] and len(P["keys"]) == 4
    a = json.loads(audit.read_text())
    assert a["truth_identities_present_before"] == 1 and a["truth_rows_added"] == 1
    assert a["truth_identities_present_after"] == 2 == a["npx_identities"] and a["add_failed"] == 0
    assert np.all(np.diff(P["mass"]) >= 0)


def test_wrapper_counts_fingerprint_failures(tmp_path):
    truth = NV.TruthSets.from_smiles(["CC(=O)O"])
    tj, aj, audit = tmp_path / "t.json", tmp_path / "a.json", tmp_path / "audit.json"
    truth.to_json(tj)
    aj.write_text(json.dumps([["CC(=O)O", "QTBSBXVTEAMEQO"]]))
    E = SimpleNamespace(build_pool=lambda L, w: _pool(), fp_and_mass=lambda s: None)
    P = N2.wrap_eng_build_pool_add(E, str(aj), str(tj), str(audit))(None, 1)
    a = json.loads(audit.read_text())
    assert len(P["keys"]) == 3 and a["add_failed"] == 1 and a["truth_identities_present_after"] == 0


def test_eng_block_patches_runner_once(tmp_path):
    p = tmp_path / "eng_runner.py"
    p.write_text("import os, sys\ndef main():\n" + NV.ENG_ANCHOR + "    E.main()\n")
    N2.patch_eng_runner_file(p)
    t = p.read_text()
    assert t.count("if os.environ.get('NPX_ADD_TRUTH_JSON')") == 1 and t.count("wrap_eng_build_pool_add") == 1
    compile(t, "eng_runner", "exec")


def test_builder_nospece2_has_patches_and_unchanged_ranking_cells(tmp_path, monkeypatch):
    b = _builder()
    monkeypatch.setattr(b, "KDIR", tmp_path)
    out = b.build("nospece2", smoke=True, bio="ccby")
    nb = json.loads(next(out.glob("*.ipynb")).read_text(encoding="utf-8"))
    src = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    assert "NPX_MASK, NPX_SMOKE = 'nospece2', True" in src
    for s in ("import npx_nospece2 as N2", "N2.setup(", "N2.patch_eng_runner_file(", "N2.finalize("):
        assert src.count(s) == 1, s
    assert "NPX.patch_eng_runner_file(" not in src                      # the dbdrop engine-2 filter is not wired
    assert b.segments(nb) == PR.source_cells(PR.NOTEBOOK)
    meta = json.loads((out / "kernel-metadata.json").read_text())
    assert "sergiomalv/casmi-chebi-lmsd-structures" in meta["dataset_sources"]
    assert "prvsiyan/chebi-lipidmaps-casmi26" not in meta["dataset_sources"]
    assert meta["enable_internet"] is False and meta["id"].endswith("enveda-exp002-npx-nospece2-ccby")


def test_default_builds_do_not_embed_nospece2(tmp_path, monkeypatch):
    b = _builder()
    monkeypatch.setattr(b, "KDIR", tmp_path)
    out = b.build("nospec", smoke=True)
    src = next(out.glob("*.ipynb")).read_text(encoding="utf-8")
    assert "npx_nospece2" not in src and "N2." not in src
