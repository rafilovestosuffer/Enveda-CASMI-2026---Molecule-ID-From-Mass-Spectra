"""expA65: E1 (timsTOF GLACIER fine-tune) in the FINAL fused-list rerank (metric-fusion overlay), CPU replay.

Variants (pre-registered before any result was seen, 14 Oct 2026):
  e1blind_w1 : E1 only where pretrained GLACIER has no score (ICE branch -> ICE+E1; nothing -> E1). Primary.
  e1all_w1   : E1 added next to GLACIER / ICE in every branch, weight 1. Secondary.
  e1all_libsafe : e1all, but E1 is used only when the molecule's lib_max < LIB_TAU (0.9, the pipeline's existing
                  library-hit constant, not tuned). Pre-registered AFTER e1all/e1blind failed the lib clause
                  (lib -0.017 / -0.005), BEFORE any libsafe number was seen. Same pass rule. FAILED (lib -0.014).
  e1all_agreelock : e1all, but E1 is not used when the pre-fusion list's top-1, engine 2's top-1 and the fused
                  top-1 are the same metric identity. Hypothesis FROM the NPX loss diagnosis (lib: 7/7 E1 top-1
                  changes with engine agreement were losses), so NPX is in-sample for it. Its test is the fold0_np
                  lib/nospec/dbdrop E1 caches (0 overlap with NPX): lib delta >= -0.003 and dbdrop CI low >= 0.
Rule: primary passes only if NPX lib delta vs c020 >= -0.003 AND NPX dbdrop paired CI lower bound >= 0
      AND the HOLD-180 within-formula check (fwd_hold) is positive. Aggregates only.
"""
import json, os, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import production_replay as PR
import npx_validation as NV

OLD_GL = "[{}, _gl], [ICE_LAM, GL_LAM], top_n=len(_candidates))"
OLD_ICE = """        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score
            _order = ice_fuse.rerank(_candidates, _keys, _scores, [_form2(s) for s in _candidates], _ice,
                                     lam=ICE_LAM, top_n=len(_candidates))
            _candidates = [_candidates[i] for i in _order]
"""
NEW_ICE = """        elif _ice or _e1:   # child-023: ICEBERG + E1 where GLACIER has no score
            _order = gl_fuse.rerank_multi(_candidates, _keys, _scores, [_form2(s) for s in _candidates],
                                          [_ice, _e1], [ICE_LAM, C23_W_E1], top_n=len(_candidates))
            _candidates = [_candidates[i] for i in _order]
"""
E1_DEF = "        _gl = gl_of(_mid)\n"
E1_NEW = E1_DEF + "        _e1 = E1_SCORES.get(_mid, {}) if isinstance(E1_SCORES, dict) else {}\n"
LOCK = ("        if C23_LOCK and _candidates and _first and _engine.get('smiles') and "
        "metric_identity(_first[0]) == metric_identity(_engine['smiles'][0]) == metric_identity(_candidates[0]):\n"
        "            _e1 = {}\n")
LIBSAFE = E1_NEW + "        if C23_LIBSAFE and BASE.get(_mid, ([], [], 0.0))[2] >= LIB_TAU:\n            _e1 = {}\n"


def cells_for(variant, w, libsafe=False, lock=False):
    c = dict(PR.source_cells())
    ov = c["overlay"]
    assert ov.count(OLD_ICE) == 1 and ov.count(OLD_GL) == 1 and ov.count(E1_DEF) == 1
    ov = ov.replace(E1_DEF, LIBSAFE + LOCK).replace(OLD_ICE, NEW_ICE)
    if variant == "e1all":
        ov = ov.replace(OLD_GL, "[{}, _gl, _e1], [ICE_LAM, GL_LAM, C23_W_E1], top_n=len(_candidates))")
    c["overlay"] = f"C23_W_E1 = {w}\nC23_LIBSAFE = {libsafe}\nC23_LOCK = {lock}\n" + ov
    return c


def run(d):
    d = Path(d)
    data = (PR.load_npx_stage(d / "npx" / "stage_cache") if (d / "npx").exists()
            else PR.load_stage(d / "stage_cache", "dbdrop" in d.name))
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    out, rr = dict(dir=Path(d).name, mask=data["meta"].get("mask", d.name),
                   e1_molecules=sum(1 for v in data["e1"].values() if v)), {}
    for name, cells in [("c020", PR.source_cells()), ("e1blind_w1", cells_for("e1blind", 1.0)),
                        ("e1all_w1", cells_for("e1all", 1.0)),
                        ("e1all_libsafe", cells_for("e1all", 1.0, True)),
                        ("e1all_agreelock", cells_for("e1all", 1.0, lock=True))]:
        sub, _, _ = PR.replay(data, "c020", cells)
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        out[name], rr[name] = NV.score_lists(lists, truth, data["key"])
    for name in ("e1blind_w1", "e1all_w1", "e1all_libsafe", "e1all_agreelock"):
        dl, lo, hi = PR.H.bootstrap_delta(rr[name], rr["c020"])
        out[name + "_vs_c020"] = dict(delta=dl, ci=[lo, hi], wins=int((rr[name] > rr["c020"]).sum()),
                                      losses=int((rr[name] < rr["c020"]).sum()))
    return out


if __name__ == "__main__":
    res = [run(d) for d in sys.argv[1:]]
    print(json.dumps(res, indent=1, default=float))
    Path(os.environ.get("OUT", "reports/val/e1_final_study.json")).write_text(json.dumps(res, indent=1, default=float))
