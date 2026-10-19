"""Weak-library same-formula swap: both forward models must prefer the isomer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor" / "fork_src"))
import fusion_core as fc  # noqa: E402


def _form(s):
    return "F" if s in ("true", "wrong") else "G"


def test_both_models_promote_same_formula_isomer():
    out = fc.isomer_agree_swap(
        ["wrong", "true", "other"],
        {"wrong": 0.1, "true": 0.4},
        {"wrong": 0.2, "true": 0.5},
        _form, lambda s: s,
    )
    assert out[0] == "true"
    assert out[1] == "wrong"
    assert "other" in out


def test_one_model_missing_does_not_swap():
    out = fc.isomer_agree_swap(
        ["wrong", "true"],
        {"wrong": 0.1, "true": 0.9},
        {"wrong": 0.2},
        _form, lambda s: s,
    )
    assert out[0] == "wrong"


def test_disagreement_does_not_swap():
    out = fc.isomer_agree_swap(
        ["wrong", "true"],
        {"wrong": 0.1, "true": 0.9},
        {"wrong": 0.8, "true": 0.2},
        _form, lambda s: s,
    )
    assert out[0] == "wrong"


def test_different_formula_does_not_swap():
    out = fc.isomer_agree_swap(
        ["wrong", "other"],
        {"wrong": 0.1, "other": 0.9},
        {"wrong": 0.1, "other": 0.9},
        _form, lambda s: s,
    )
    assert out[0] == "wrong"


def test_margin_blocks_a_small_agreement():
    out = fc.isomer_agree_swap(
        ["wrong", "true"],
        {"wrong": 0.10, "true": 0.12},
        {"wrong": 0.10, "true": 0.12},
        _form, lambda s: s, margin=0.02,
    )
    assert out[0] == "wrong"
    out = fc.isomer_agree_swap(
        ["wrong", "true"],
        {"wrong": 0.10, "true": 0.20},
        {"wrong": 0.10, "true": 0.20},
        _form, lambda s: s, margin=0.02,
    )
    assert out[0] == "true"


def test_build_submission_gates_on_lib_max():
    base = {
        "hi": [["wrong", "true"], ["wrong", "true"], 0.8, [1.0, 0.0], ["F", "F"], [1, 2]],
        "lo": [["wrong", "true"], ["wrong", "true"], 0.2, [1.0, 0.0], ["F", "F"], [1, 2]],
    }
    eng = {
        "hi": {"smiles": ["wrong"], "keys": ["wrong"]},
        "lo": {"smiles": ["wrong"], "keys": ["wrong"]},
    }
    ice = {"hi": {"wrong": 0.1, "true": 0.9}, "lo": {"wrong": 0.1, "true": 0.9}}
    gl = {"hi": {"wrong": 0.1, "true": 0.9}, "lo": {"wrong": 0.1, "true": 0.9}}
    cfg = dict(POP_MU=0.0, FRAG_LAM=0.0, FUSE_ALPHA=0.0, ISO_MAX_LIB=0.5, FUSE_N=5)
    sub, stats = fc.build_submission(
        base, {}, eng, ice, gl, cfg, ["hi", "lo"], ["hi", "lo"],
        score_key=lambda s: s, formula=_form, log=lambda *a: None,
    )
    got = dict(zip(sub.molecule_id, sub.smiles))
    assert got["hi"].split(";")[0] == "wrong"
    assert got["lo"].split(";")[0] == "true"
    assert stats["iso"]["flips"] == 1
