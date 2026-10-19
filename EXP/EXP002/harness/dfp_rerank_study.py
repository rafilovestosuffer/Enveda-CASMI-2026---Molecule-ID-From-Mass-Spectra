"""DreamsFP as a re-rank score in the final-list stages (D-2026-10-19-08): CPU replay of the c027 stack on the NPX panels
with the stage cache's E1 score dict replaced by DreamsFP f.z.

    DFP_TAG=fed20k .venv/Scripts/python.exe EXP/EXP002/harness/dfp_rerank_study.py

Reuses c027_stack_study (cells_for, load, the E1 branches, scoring and bootstrap) unchanged; only data['e1'] is swapped
for reports/val/<panel>/npx/stage_cache/dfp_<tag>.json (EXP/EXP002/dreamsfp/npx_dfp_scores.py). Variants = the study's
e1gap / e1frag / e1all_lock run on DreamsFP scores (reported as dfpgap / dfpfrag / dfpall_lock), reference c027r.
Output: reports/val/dfp_rerank_<tag>.json (aggregates only; no identifiers, spectra or labels).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c027_stack_study as CS  # noqa: E402
import npx_validation as NV  # noqa: E402

PANELS = ["enveda-exp002-npx-lib-full", "enveda-exp002-npx-dbdrop-full", "enveda-exp002-npx-nospece2-ccby"]
VARIANTS = {"c027r": CS.VARIANTS["c027r"], "dfpgap": CS.VARIANTS["e1gap"], "dfpfrag": CS.VARIANTS["e1frag"],
            "dfpall_lock": CS.VARIANTS["e1all_lock"]}
PRIMARY, SECONDARY, REFERENCE = "dfpgap", ("dfpfrag", "dfpall_lock"), "c027r"


def run(panel, frag, tag):
    data, frag_path = CS.load(panel, frag)
    dfp = json.loads((CS.VAL / panel / "npx" / "stage_cache" / f"dfp_{tag}.json").read_text())
    data["e1"] = {str(m): v for m, v in dfp.items()}                      # the only change vs c027_stack_study
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    gaps = CS.gap_ids(data)
    out = dict(panel=panel, molecules=len(truth), gap_molecules=len(gaps),
               gap_with_dfp=sum(1 for m in gaps if any(v is not None for v in (data["e1"].get(m) or {}).values())))
    rr, lists_by = {}, {}
    for name, cfg in VARIANTS.items():
        cells = CS.cells_for(cfg)
        cov, tags = CS.CACHE / f"cov_dfp_{panel}_{name}.json", CS.CACHE / f"e2r2_dfp_{panel}_{name}.json"
        for f in (cov, tags):
            f.unlink(missing_ok=True)
        pre = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
               f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n")
        cells["overlay"] = pre + cells["overlay"]
        sub, _, st = CS.PR.replay(data, "c009", cells)
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        out[name], rr[name] = NV.score_lists(lists, truth, data["key"])
        lists_by[name] = lists
    order = list(truth)
    gi = np.array([m in gaps for m in order])
    for name in VARIANTS:
        if name == REFERENCE:
            continue
        dl, lo, hi = CS.PR.H.bootstrap_delta(rr[name], rr[REFERENCE])
        diff = rr[name] - rr[REFERENCE]
        out[f"{name}_vs_{REFERENCE}"] = dict(delta=dl, ci=[lo, hi], wins=int((diff > 0).sum()), losses=int((diff < 0).sum()),
                                             changed_lists=sum(1 for m in order if lists_by[name][m][:25] != lists_by[REFERENCE][m][:25]),
                                             gap_delta=float(diff[gi].mean()) if gi.any() else None)
    return out, {k: v.tolist() for k, v in rr.items()}


def main():
    tag = os.environ.get("DFP_TAG", "fed20k")
    frag, frag_sha = CS.frag_module()
    res, pooled = [], {}
    for p in PANELS:
        r, rr = run(p, frag, tag)
        res.append(r)
        print(p, json.dumps({k: (round(v["mrr"], 4) if isinstance(v, dict) and "mrr" in v else None)
                             for k, v in r.items() if k in VARIANTS}),
              json.dumps({k: {kk: (round(vv, 4) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk != "ci"}
                          for k, v in r.items() if k.endswith("_vs_c027r")}), flush=True)
        for k, v in rr.items():
            pooled.setdefault(k, []).extend(v)
    summary = {}
    for name in (PRIMARY,) + SECONDARY:
        a, b = np.asarray(pooled[name]), np.asarray(pooled[REFERENCE])
        below = [r["panel"] for r in res if r[f"{name}_vs_{REFERENCE}"]["ci"][1] < 0]
        summary[name] = dict(pooled_delta=float((a - b).mean()), n=int(len(a)), panels_ci_below_0=below,
                             rule_pass=bool((a - b).mean() > 0 and not below))
    p = summary[PRIMARY]
    choice = PRIMARY if p["rule_pass"] else None
    for name in SECONDARY:
        s = summary[name]
        if s["rule_pass"] and s["pooled_delta"] >= (p["pooled_delta"] if p["rule_pass"] else 0.0) + 0.002:
            if choice is None or s["pooled_delta"] > summary[choice]["pooled_delta"]:
                choice = name
    out = dict(tag=tag, frag_source_sha256=frag_sha, panels=res, pooled=summary, decision=dict(choice=choice))
    dest = CS.VAL / f"dfp_rerank_{tag}.json"
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(dict(pooled=summary, decision=out["decision"]), indent=1, default=float))


if __name__ == "__main__":
    main()
