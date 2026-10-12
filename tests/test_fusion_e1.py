"""fusion_core PC_XREORDER (child-015/017 cross-formula PubChem reorder) and E1_FALLBACK_LIB (child-018)."""

import copy
import sys
import types
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vendor" / "fork_src"))
import fusion_core as fc  # noqa: E402


def _z(v):
    v = np.array(v, float); ok = np.isfinite(v)
    if ok.sum() < 2:
        return np.zeros_like(v)
    v[ok] = (v[ok] - v[ok].mean()) / (v[ok].std() + 1e-9); v[~ok] = 0.0
    return v


PC = {"m": dict(pc=["a", "b", "c", "d"], pc_fz=[10.0, 9.0, 8.0, 7.0], pc_keys=["ka", "kb", "kc", "kd"],
                pc_form=["F", "F", "G", "G"], fz_top=None, best_pool_fz=0.0, target=1.0),
      "short": dict(pc=["x"], pc_fz=[1.0], pc_keys=["kx"], fz_top=None, best_pool_fz=0.0)}
ICE = {"m": {"a": 0.1, "b": 0.2, "c": None, "d": 0.9}}
GL = {"m": {"a": 0.2, "b": 0.1, "c": 0.3, "d": 0.8}}
E1 = {"m": {"a": 0.0, "b": 0.1, "c": 0.95, "d": 0.2}}


def test_pc_xreorder_matches_child015_017_formula():
    w = dict(ice=1.0, gl=1.0, e1=1.0)
    out, st = fc.pc_xreorder(PC, ICE, GL, E1, w)
    lst = PC["m"]["pc"]
    nan = float("nan")
    s = (_z(PC["m"]["pc_fz"]) + _z([ICE["m"][x] if ICE["m"][x] is not None else nan for x in lst])
         + _z([GL["m"][x] for x in lst]) + _z([E1["m"][x] for x in lst]))
    o = list(np.argsort(-s, kind="stable"))
    assert out["m"]["pc"] == [lst[i] for i in o]
    assert out["m"]["pc_keys"] == [PC["m"]["pc_keys"][i] for i in o]
    assert out["m"]["pc_fz"] == [PC["m"]["pc_fz"][i] for i in o]
    assert out["m"]["pc_form"] == [PC["m"]["pc_form"][i] for i in o]
    assert out["m"]["fz_top"] == 10.0                      # gate input frozen at the original top f.z
    assert out["short"]["pc"] == ["x"] and out["short"]["fz_top"] is None   # < 2 structures: untouched
    assert st == dict(molecules=1, top1_changed=int(o[0] != 0), errors=0)
    assert PC["m"]["pc"] == ["a", "b", "c", "d"] and PC["m"]["fz_top"] is None   # input not mutated


def test_pc_xreorder_e1_term_is_noop_without_e1_scores():
    a, _ = fc.pc_xreorder(PC, ICE, GL, None, dict(ice=1.0, gl=1.0))
    b, _ = fc.pc_xreorder(PC, ICE, GL, {}, dict(ice=1.0, gl=1.0, e1=1.0))
    assert a == b
    c, _ = fc.pc_xreorder(PC, ICE, GL, E1, dict(ice=1.0, gl=1.0, e1=1.0))
    assert c["m"]["pc"] != a["m"]["pc"]                    # with E1 scores the term does move the list


def test_pc_xreorder_keeps_existing_fz_top():
    pc = copy.deepcopy(PC); pc["m"]["fz_top"] = 42.0
    out, _ = fc.pc_xreorder(pc, ICE, GL, E1, dict(ice=1.0, gl=1.0, e1=1.0))
    assert out["m"]["fz_top"] == 42.0


def _run(cfg, pc=None, eng=None, ice=None, gl=None, e1=None, base=None, gl_fuse=None):
    base = base or {"m": [["p1", "p2", "p3"], ["p1", "p2", "p3"], 0.2, [3.0, 2.0, 1.0], ["H", "H", "H"],
                          [0, 1, 2]]}
    mids = list(base)
    return fc.build_submission(base, pc or {}, eng or {}, ice or {}, gl or {}, cfg, mids, mids,
                               gl_fuse=gl_fuse, score_key=lambda s: s, formula=lambda s: s[0].upper(),
                               log=lambda *a: None, e1_scores=e1)


def test_build_submission_xreorder_default_off_and_gate_unchanged():
    # lib_max 0.2 < LIB_TAU: merge runs. rel = fz_top - best_pool_fz = 10 > REL_TH 5 -> aggressive slots [2, 4].
    pc = {"m": dict(pc=["a", "b", "c", "d"], pc_fz=[10.0, 9.0, 8.0, 1.0], pc_keys=["a", "b", "c", "d"],
                    fz_top=None, best_pool_fz=0.0)}
    e1 = {"m": {"a": 0.0, "b": 0.0, "c": 0.0, "d": 1.0}}
    cfg = dict(REL_TH=5.0, SLOTS_AGG=[2, 4], SLOTS_GENTLE=[3], TOPN=3)
    off, st0 = _run(cfg, pc=pc, e1=e1)
    off2, _ = _run(cfg, pc=pc)                            # e1_scores without PC_XREORDER changes nothing
    assert off.equals(off2)
    assert off.smiles[0].split(";")[:4] == ["p1", "a", "p2", "b"]
    on, st1 = _run(dict(cfg, PC_XREORDER=dict(ice=0.0, gl=0.0, e1=5.0)), pc=pc, e1=e1)
    assert on.smiles[0].split(";")[1] == "d"               # E1 pulls d to the head of the PubChem list
    assert st1["merge"]["aggressive"] == st0["merge"]["aggressive"] == 1   # reordered pc_fz[0] = 1 would be gentle
    assert st1["pc_xreorder"]["molecules"] == 1


class _FakeGL(types.SimpleNamespace):
    """gl_fuse stand-in: re-sorts by the first score dict (higher first), records the calls."""

    def __init__(self):
        super().__init__(calls=[])

    def rerank_multi(self, smis, keys, scores, forms, dicts, lams, top_n=60):
        self.calls.append((list(smis), [dict(d) for d in dicts], list(lams)))
        d = dicts[0]
        return sorted(range(len(smis)), key=lambda i: -(d.get(smis[i]) if d.get(smis[i]) is not None else -1e9))


def _fb(cfg, lib=0.2, ice=None, gl=None, eng=True, e1=None):
    base = {"m": [["p1", "p2", "p3"], ["p1", "p2", "p3"], lib, [3.0, 2.0, 1.0], ["P", "P", "P"], [0, 1, 2]]}
    e = {"m": {"smiles": ["p1"], "keys": ["p1"]}} if eng else {}
    e1 = {"m": {"p1": 0.1, "p2": 0.2, "p3": 0.9, "zz": None}} if e1 is None else e1
    g = _FakeGL()
    sub, st = _run(cfg, eng=e, ice=ice, gl=gl, e1=e1, base=base, gl_fuse=g)
    return sub.smiles[0].split(";"), st, g


def test_e1_fallback_reranks_when_no_ice_and_no_gl():
    cfg = dict(E1_FALLBACK_LIB=0.9, FUSE_ALPHA=0.0)
    lst, st, g = _fb(cfg)
    assert lst[0] == "p3"
    assert st["fuse"]["e1_fallback"] == 1 and st["fuse"]["e1_top1_changed"] == 1
    assert g.calls[0][1] == [{"p1": 0.1, "p2": 0.2, "p3": 0.9}] and g.calls[0][2] == [1.0]   # None dropped, lam 1


def test_e1_fallback_off_by_default_and_gated():
    lst, st, g = _fb(dict(FUSE_ALPHA=0.0))                                  # default: off
    assert lst[0] == "p1" and not g.calls and "e1_fallback" not in st["fuse"]
    lst, _, g = _fb(dict(E1_FALLBACK_LIB=0.9, FUSE_ALPHA=0.0), lib=0.95)     # library hit
    assert lst[0] == "p1" and not g.calls
    lst, _, g = _fb(dict(E1_FALLBACK_LIB=0.9, FUSE_ALPHA=0.0), gl={"m": {"p1": 0.5, "p2": 0.1}})   # GL has scores
    assert lst[0] == "p1" and not g.calls
    lst, _, g = _fb(dict(E1_FALLBACK_LIB=0.9, FUSE_ALPHA=0.0, ICE_LAM=0.0),
                    ice={"m": {"p1": 0.5, "p2": 0.1}})                      # ICE has scores (ice_fuse None here)
    assert lst[0] == "p1" and not g.calls
    lst, _, g = _fb(dict(E1_FALLBACK_LIB=0.9, FUSE_ALPHA=0.0), eng=False)   # no engine-2 list: no fused list
    assert lst[0] == "p1" and not g.calls
    lst, _, g = _fb(dict(E1_FALLBACK_LIB=0.9, FUSE_ALPHA=0.0), e1={})       # no E1 scores
    assert lst[0] == "p1" and not g.calls


def test_e1_fallback_ignores_all_none_ice_and_gl():
    lst, st, _ = _fb(dict(E1_FALLBACK_LIB=0.9, FUSE_ALPHA=0.0),
                     ice={"m": {"p1": None}}, gl={"m": {"p2": None}})
    assert lst[0] == "p3" and st["fuse"]["e1_fallback"] == 1
