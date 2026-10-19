"""Regression checks for the E1 overwrite and exact notebook patch boundary."""
import copy
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "EXP/EXP002/harness"))
import production_replay as P
from audit_pc_singlepass import replay_pc


@pytest.fixture(scope="module")
def modules():
    path = P.DEFAULTS["nospec"].parent / "fwd"
    return (P.load_module(path / "fuse.py", "test_ice"), P.load_module(path / "gl_fuse.py", "test_gl"))


def example():
    pc = {"m": dict(pc=["A", "B", "C"], pc_keys=["a", "b", "c"],
                   pc_form=["F"] * 3, pc_fz=[0.02, 0.01, 0.0], fz_top=0.02,
                   best_pool_fz=0.01, S=7.0, top_pop=6.0)}
    flat = {"m": dict(A=0.5, B=0.5, C=0.5)}
    e1 = {"m": dict(A=0.0, B=1.0, C=0.0)}
    return pc, flat, e1


def test_second_pass_erases_e1_and_singlepass_retains_it(modules):
    pc, flat, e1 = example()
    original = copy.deepcopy(pc)
    cross, after = replay_pc(pc, flat, flat, e1, "c020", modules)
    cross_fixed, fixed = replay_pc(pc, flat, flat, e1, "c021_singlepass", modules)
    assert cross["m"][0] == "B"
    assert after["m"][0] == "A"
    assert fixed == cross_fixed == cross
    assert pc == original, "Cached input must remain unchanged between variants"


@pytest.mark.parametrize("values", [{}, {"A": 0.9}, {"A": float("nan"), "B": None},
                                    {"A": float("inf"), "B": 0.3}, {"A": True, "B": 0.3}])
def test_missing_e1_coverage_retains_parent_behavior(values, modules):
    pc, flat, _ = example()
    e1 = {"m": values}
    assert not P.e1_covered(pc["m"], values)
    assert replay_pc(pc, flat, flat, e1, "c020", modules) == replay_pc(pc, flat, flat, e1, "c021_singlepass", modules)


def test_child021_only_changes_the_pubchem_second_pass():
    spec = importlib.util.spec_from_file_location("child21", ROOT / "EXP/EXP002/children/child-021/build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    parent = json.loads(P.NOTEBOOK.read_text(encoding="utf-8"))
    child = module.patch(copy.deepcopy(parent))
    old = ["".join(c["source"]) for c in parent["cells"] if c["cell_type"] == "code"]
    new = ["".join(c["source"]) for c in child["cells"] if c["cell_type"] == "code"]
    changes = [(a, b) for a, b in zip(old, new) if a != b]
    assert len(old) == len(new) and len(changes) == 1
    a, b = changes[0]
    assert b.replace(module.HELPER, "").replace(module.NEW, module.OLD) == a
    assert module.OLD == P.OLD_PC_IF
    # Same coverage predicate in the notebook and local diagnostic.
    ns = dict(np=np, PC={}, E1_SCORES={})
    exec(module.HELPER, ns)
    for values in ({}, {"A": 1.0}, {"A": 0.0, "B": 1.0}, {"A": False, "B": 1.0}):
        pc, _, _ = example()
        assert ns["_c21_e1_covered"](pc["m"], values) == P.e1_covered(pc["m"], values)
    with pytest.raises(AssertionError):
        module.patch(child)
