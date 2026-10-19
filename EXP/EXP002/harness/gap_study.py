"""expA70: forward-model GAP molecules (no GLACIER score and no finite ICEBERG score) get an E1 rerank of the final
fused list. CPU replay of the actual c020 ranking cells (overlay + consensus), same mechanics as e1_final_study.

Motivation: 34/400 hidden-test molecules have no [M+H]+ spectrum (27 negative-only), so GLACIER cannot score them and
ICEBERG (MassSpecGym [M+H]+/[M+Na]+) mostly cannot either; their final list is ranked without forward evidence. E1
(timsTOF GLACIER fine-tune) was trained with negative adducts; HOLD-180 within-formula negative mode: E1 +0.117 vs
nothing (expA65 context). The public v7c FragGap fills the same gap with MetFrag-lite (0.440 -> 0.441).
Relation to earlier work: e1blind_w1 (expA65) used E1 in the gap AND added it to the ICE-only branch; it was mixed
(NPX lib -0.005 [-0.013, 0], dbdrop +0.005). This study isolates the gap branch only, so it is post-hoc relative
to e1blind (same family, narrower scope) and is labelled so.

Variants (fixed 16 Oct 2026 before any gap number was computed):
  e1gap_w1      : gap molecules only, E1 weight 1.0 (the e1_final_study weight), both overlay and consensus cells.
  e1gap_libsafe : e1gap_w1, skipped when the molecule's lib_max >= LIB_TAU (pipeline constant 0.9, not tuned).
  e1gap_lock    : SECONDARY, added after the first two were seen (gap molecules lost on lib masks): e1gap_w1 plus the
                  expA66 agree-lock (no E1 when pre-fusion top-1 = engine-2 top-1 = fused top-1). The lock itself was
                  fixed in expA66 and replicated on fold0_np lib; combining it here is post-hoc and labelled so.
PRE-REGISTERED RULE (primary e1gap_w1): pass iff no panel's paired 95% CI lies entirely below 0 AND the
molecule-pooled delta over all panels is > 0. Panels: NPX lib/dbdrop full + fold0_np lib/nospec/dbdrop E1 caches.
A pass makes E1-gap a candidate child; it is not LB evidence. Aggregates only.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import npx_validation as NV  # noqa: E402
import production_replay as PR  # noqa: E402

ICE_ANCHOR = "        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score\n"
GL_DEF = "        _gl = gl_of(_mid)\n"
E1_DEF = GL_DEF + ("        _e1 = E1_SCORES.get(_mid, {}) if isinstance(E1_SCORES, dict) else {}\n"
                   "        if GAP_LIBSAFE and _base_lib(_mid) >= LIB_TAU:\n"
                   "            _e1 = {}\n")
GAP_BRANCH = ("        elif (_e1 and not _gl and not any(v is not None for v in (_ice or {}).values())\n"
              "              and not (GAP_LOCK and _candidates and _first and _engine.get('smiles') and metric_identity(_first[0])\n"
              "                       == metric_identity(_engine['smiles'][0]) == metric_identity(_candidates[0]))):   # expA70 gap\n"
              "            _order = gl_fuse.rerank_multi(_candidates, _keys, _scores, [_form2(s) for s in _candidates],\n"
              "                                          [_e1], [GAP_W_E1], top_n=len(_candidates))\n"
              "            _candidates = [_candidates[i] for i in _order]\n")
HEADER = ("GAP_W_E1 = {w}\nGAP_LIBSAFE = {libsafe}\nGAP_LOCK = {lock}\n"
          "def _base_lib(m):\n"
          "    v = BASE.get(m) if isinstance(BASE, dict) else None\n"
          "    if v is None:\n"
          "        v = BASE.get(str(m)) if isinstance(BASE, dict) else None\n"
          "    return float(v[2]) if v is not None and len(v) > 2 else 0.0\n")


def cells_for(w=1.0, libsafe=False, lock=False):
    c = dict(PR.source_cells())
    for name in ("overlay", "consensus"):
        src = c[name]
        assert src.count(ICE_ANCHOR) == 1 and src.count(GL_DEF) == 1, name
        src = src.replace(GL_DEF, E1_DEF).replace(ICE_ANCHOR, GAP_BRANCH + ICE_ANCHOR)
        c[name] = HEADER.format(w=w, libsafe=libsafe, lock=lock) + src
    return c


def gap_ids(data):
    has = lambda d, m: any(v is not None for v in ((d or {}).get(m) or {}).values())
    return {str(m) for m in data["lab"]["smiles"].index if not has(data["gl"], m) and not has(data["ice"], m)}


def run(d):
    d = Path(d)
    data = (PR.load_npx_stage(d / "npx" / "stage_cache") if (d / "npx").exists()
            else PR.load_stage(d / "stage_cache", "dbdrop" in d.name))
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    gaps = gap_ids(data)
    out, rr = dict(dir=d.name, molecules=len(truth), gap_molecules=len(gaps),
                   gap_with_e1=sum(1 for m in gaps if any(v is not None for v in (data["e1"].get(m) or {}).values()))), {}
    for name, cells in [("c020", PR.source_cells()), ("e1gap_w1", cells_for(1.0)),
                        ("e1gap_libsafe", cells_for(1.0, True)), ("e1gap_lock", cells_for(1.0, lock=True))]:
        sub, _, _ = PR.replay(data, "c020", cells)
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        out[name], rr[name] = NV.score_lists(lists, truth, data["key"])
        if name != "c020":
            changed = sum(1 for m in lists if lists[m][:25] != ref_lists.get(m, [])[:25])
            out[name]["changed_lists"] = changed
            out[name]["changed_outside_gap"] = sum(1 for m in lists if m not in gaps
                                                   and lists[m][:25] != ref_lists.get(m, [])[:25])
        else:
            ref_lists = lists
    order = list(truth)
    gi = np.array([m in gaps for m in order])
    for name in ("e1gap_w1", "e1gap_libsafe", "e1gap_lock"):
        dl, lo, hi = PR.H.bootstrap_delta(rr[name], rr["c020"])
        diff = rr[name] - rr["c020"]
        out[name + "_vs_c020"] = dict(delta=dl, ci=[lo, hi], wins=int((diff > 0).sum()), losses=int((diff < 0).sum()),
                                      gap_delta=float(diff[gi].mean()) if gi.any() else None)
    return out, {k: v.tolist() for k, v in rr.items()}


if __name__ == "__main__":
    res, pooled = [], {}
    for d in sys.argv[1:]:
        r, rr = run(d)
        res.append(r)
        for k, v in rr.items():
            pooled.setdefault(k, []).extend(v)
    summary = {}
    for name in ("e1gap_w1", "e1gap_libsafe", "e1gap_lock"):
        a, b = np.asarray(pooled[name]), np.asarray(pooled["c020"])
        summary[name] = dict(pooled_delta=float((a - b).mean()), n=int(len(a)),
                             any_ci_below_0=any(r[name + "_vs_c020"]["ci"][1] < 0 for r in res))
        summary[name]["rule_pass"] = bool(summary[name]["pooled_delta"] > 0 and not summary[name]["any_ci_below_0"])
    out = dict(panels=res, pooled=summary)
    print(json.dumps(out, indent=1, default=float))
    Path(os.environ.get("OUT", "reports/val/gap_study.json")).write_text(json.dumps(out, indent=1, default=float))
