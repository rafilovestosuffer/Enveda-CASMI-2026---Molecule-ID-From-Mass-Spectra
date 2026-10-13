"""NPX validation kernels: build invariants, shared metric code, purge matching, and dump -> replay -> equality."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import npx_validation as NV  # noqa: E402
import production_replay as PR  # noqa: E402
import npx_equality as EQ  # noqa: E402

KDIR = ROOT / "EXP/EXP002/kernels"


def _builder():
    spec = importlib.util.spec_from_file_location("bnk", ROOT / "EXP/EXP002/patches/build_npx_kernel.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _nb(mask):
    meta = json.loads((KDIR / f"npx_{mask}" / "kernel-metadata.json").read_text(encoding="utf-8"))
    return meta, json.loads((KDIR / f"npx_{mask}" / meta["code_file"]).read_text(encoding="utf-8"))


@pytest.mark.parametrize("mask", NV.MASKS)
def test_built_kernel_metadata_and_compile(mask):
    meta, nb = _nb(mask)
    assert meta["id"] == f"rafiurrahman01/enveda-exp002-npx-{mask}"
    assert meta["enable_gpu"] and not meta["enable_internet"] and meta["is_private"]
    assert meta["machine_shape"] == "NvidiaTeslaT4"
    assert "dmitriigluzdov/casmi26-fold-safe-fpnet" in meta["dataset_sources"]
    for i, c in enumerate(nb["cells"]):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"{mask}_{i}", "exec")
    src = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
    assert f"NPX_MASK, NPX_SMOKE = {mask!r}," in src


@pytest.mark.parametrize("mask", NV.MASKS)
def test_ranking_cells_are_child020_and_blobs_current(mask, tmp_path):
    meta, nb = _nb(mask)
    cells = PR.source_cells(PR.NOTEBOOK)
    assert PR.source_cells(KDIR / f"npx_{mask}" / meta["code_file"]) == cells
    src = "".join(next(c for c in nb["cells"] if "NPX_CODE_BLOBS = " in "".join(c["source"]))["source"])
    blobs = eval(src.split("NPX_CODE_BLOBS = ", 1)[1].split("\n", 1)[0].split("   #")[0])
    assert json.loads(NV.unblob(blobs["ranking_cells.json"])) == cells
    for n in ("npx_validation.py", "production_replay.py"):
        assert NV.unblob(blobs[n]) == (ROOT / "EXP/EXP002/harness" / n).read_text(encoding="utf-8"), f"rebuild: {n}"


def test_metric_functions_are_verbatim_notebook_copies():
    nb = json.loads(PR.NOTEBOOK.read_text(encoding="utf-8"))
    cell = next("".join(c["source"]) for c in nb["cells"] if "def canonicalize_smiles_to_ik14(" in "".join(c["source"]))
    text = (ROOT / "EXP/EXP002/harness/npx_validation.py").read_text(encoding="utf-8")
    nb_fns = cell[cell.index("def canonicalize_smiles_to_ik14"):cell.index("@lru_cache")].rstrip()
    assert nb_fns in text


def test_truth_sets_match_tautomers_protomers_not_isomers():
    t = NV.TruthSets.from_smiles(["Oc1ccccn1", "CC(=O)O"])
    assert t.matches("O=c1cccc[nH]1")                 # tautomer
    assert t.matches("CC(=O)[O-]")                    # charge variant, same InChIKey14 connectivity
    assert not t.matches("CCC(=O)O") and not t.matches("Oc1cccnc1") and not t.matches("not a smiles")
    arr = t.match_array(["O=c1cccc[nH]1", "CCO", None, "CC(=O)O"])
    assert arr.tolist() == [True, False, False, True]


def test_pc_patches_apply_once_and_compile():
    import ast
    nb = json.loads(PR.NOTEBOOK.read_text(encoding="utf-8"))
    cell = next("".join(c["source"]) for c in nb["cells"] if "RUNNER = " in "".join(c["source"]))
    lits = {n.targets[0].id: n.value.value for n in ast.parse(cell).body
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)}
    compile(NV.patch_pc_runner(lits["RUNNER"]), "runner", "exec")
    compile(NV.patch_pc_core(lits["CORE"]) + lits["V17_PATCH"], "core", "exec")
    with pytest.raises(ValueError):
        NV.patch_pc_core(NV.patch_pc_core(lits["CORE"]))


def test_builder_patches_each_hit_once():
    b = _builder()
    nb = json.loads(PR.NOTEBOOK.read_text(encoding="utf-8"))
    for old, new in b.PATCHES:
        b.apply_patch(nb, old, new)
    with pytest.raises(ValueError):
        b.apply_patch(nb, b.PATCHES[0][0], b.PATCHES[0][1])


# ---------------------------------------------------------------- synthetic dump: replay determinism and equality
def _synthetic_stage(root):
    stage = root / "npx" / "stage_cache"
    stage.mkdir(parents=True)
    shutil.copytree(PR.DEFAULTS["nospec"].parent / "fwd", root / "npx" / "fwd",
                    ignore=shutil.ignore_patterns("__pycache__"))
    pool = ["CCO", "CCCO", "OCCO", "CC(C)O", "CCOC", "CCN", "CCCN", "c1ccccc1O", "Cc1ccccc1", "CC(=O)O"]
    base, pc, eng, ice, gl, e1, labels = {}, {}, {}, {}, {}, {}, []
    for i in range(4):
        m = f"npx_{i:04d}"
        smis = pool[i:] + pool[:i]
        base[m] = [smis, smis, 0.5 if i % 2 else 0.95, [float(10 - j) for j in range(len(smis))],
                   ["C2H6O"] * len(smis)]
        pcs = ["CCCCO", "CCCCCO", "OCCCO"]
        pc[m] = dict(pc=pcs, pc_keys=pcs, pc_fz=[3.0, 2.0, 1.0], pc_form=["C4H10O", "C5H12O", "C3H8O2"], fz_top=3.0,
                     best_pool_fz=1.0, S=7.0 if i == 1 else 1.0, top_pop=6.0)
        eng[m] = dict(smiles=pool[::-1], keys=pool[::-1])
        ice[m] = {s: float(j % 3) for j, s in enumerate(smis + pcs)}
        gl[m] = {s: float(j % 4) for j, s in enumerate(smis + pcs)}
        e1[m] = {s: float(-j) for j, s in enumerate(pcs)}
        labels.append((m, pool[(i * 3) % len(pool)], "X"))
    NV.dump_stage(stage, base=base, pc=pc, eng=eng, ice=ice, gl=gl, e1=e1, dreams={"npx_0000": ["CCCCCCO"]},
                  meta=dict(mask="nospec", smoke=True))
    pd.DataFrame(labels, columns=["molecule_id", "smiles", "inchikey14"]).to_csv(stage / "val_labels.csv", index=False)
    allsmi = set(pool) | {"CCCCO", "CCCCCO", "OCCCO", "CCCCCCO"}
    NV.dump_json(stage / "score_key.json", {s: NV.canonicalize_smiles_to_ik14(s) for s in allsmi})
    NV.dump_json(stage / "metric_key.json", {s: NV.canonicalize_smiles_to_ik14(s) for s in allsmi})
    return stage


def test_dump_replay_equality_and_tamper_detection(tmp_path):
    stage = _synthetic_stage(tmp_path)
    cells = PR.source_cells()
    data = PR.load_npx_stage(stage)
    for v in NV.VARIANTS:
        sub, _, _ = PR.replay(data, v, cells)
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        NV.write_lists(stage / "final_lists" / f"{v}.csv", lists)
        if v == "c020":
            NV.write_lists(stage / "final_lists" / "production_c020.csv", lists)
    import hashlib
    meta = json.loads((stage / "meta.json").read_text())
    meta["cells_sha256"] = hashlib.sha256(json.dumps(cells, sort_keys=True).encode()).hexdigest()
    NV.dump_json(stage / "meta.json", meta)
    res = EQ.check_dir(tmp_path, cells)
    assert res["all_equal"] and res["cells_match_kernel"]
    prod = NV.read_lists(stage / "final_lists" / "production_c020.csv")
    m = sorted(prod)[0]
    prod[m] = prod[m][1:] + prod[m][:1]
    NV.write_lists(stage / "final_lists" / "production_c020.csv", prod)
    res = EQ.check_dir(tmp_path, cells)
    assert not res["all_equal"] and res["equality"]["c020_vs_production"]["differ"] == 1


def test_compare_lists_counts():
    a = {"x": ["A", "B"], "y": ["C"]}
    b = copy.deepcopy(a)
    assert NV.compare_lists(a, b)["identical"]
    b["y"] = ["D"]
    r = NV.compare_lists(a, b)
    assert r["differ"] == 1 and r["top1_differ"] == 1 and not r["identical"]
