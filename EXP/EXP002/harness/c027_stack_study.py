"""expA72: E1 for forward-model GAP molecules on top of the c027 stack (CPU replay, aggregates only).

The submitted lineage is c009 -> c012 (rel>150, public 0.443) -> c025 (CC BY BIO, 0.448) -> c026 (E2R2, 0.450) ->
c027 (v7c FragGap, queued). It carries no E1 at all (E1 lived only in the c020 branch). expA70 showed E1 on the
forward-model gap molecules (no GLACIER score, no finite ICEBERG score) beats c020 on the panels, but c027 already
reranks the same molecules with MetFrag-lite (FragGap). This study replays the actual ranking cells with the c027
changes applied, so the comparison is E1 against FragGap on the stack we submit.

Replay: production_replay.replay, variant 'c009' (no cross-formula PubChem reorder, no E1 in the PubChem list), with
  rel150      the merge-cell literal rel > 250 -> rel > 150 (child-012, frontier_study.cells_for)
  frag        child-027's FragGap: FRAG_GAP built exactly as the v7c cell (PREFUSION list U engine-2 list, gap
              molecules, >= 2 candidates, scores from frag_rescore.score_molecule, the identical v7c source) and the
              child-027 `elif` branch (lambda 0.5) in the metric-fusion and consensus cells
  e2r2        child-026's e2r2_row (metric-keyed engine-2 rank-2 insert), applied after the consensus cell
Fragment scores: NPX panels are scored here from the organizer spectra (train.parquet enveda-np-examples rows,
npx_validation.build_queries; manifest sha asserted). fold0_np panels reuse their stage frag.json, which the
validation kernels computed with the byte-identical frag_rescore source on BASE U ENG U PC candidates.

Variants (fixed 16 Oct 2026 before any number was computed):
  c009r        replay reference of the c009 cells
  c012r        + rel150                                (public 0.443)
  c026r        + rel150 + e2r2                         (public 0.450 with the CC BY BIO set, which these dumps lack)
  c027r        + rel150 + frag + e2r2                  (queued child-027) = REFERENCE for the E1 variants
  e1gap        c027r; a gap molecule with >= 1 finite E1 score is reranked by E1 (weight 1) instead of FragGap;
               FragGap stays the fallback where E1 is missing.                                   PRIMARY
  e1gap_lock   e1gap, but no E1 when pre-fusion top-1 = engine-2 top-1 = fused top-1 (expA66 agree-lock)
  e1frag       e1gap, but the gap rerank uses E1 (1.0) and FragGap (0.5) together
  e1all_lock   c027r + E1 next to GLACIER/ICEBERG in every branch and E1 in the gap, agree-locked, in BOTH the
               metric-fusion and consensus cells (child-023's change, without its consensus overwrite)
PRE-REGISTERED RULE (primary e1gap vs c027r): pass iff no panel's paired 95% CI lies entirely below 0 AND the
molecule-pooled delta over all five panels is > 0. A secondary variant replaces the primary only if it passes the
same rule AND its pooled delta beats the primary's by >= 0.002. Panels: NPX lib/dbdrop full, fold0_np lib/nospec/
dbdrop E1 caches. A pass makes a child candidate for a gated public calibration; it is not LB evidence. NPX channels
are exposed and the dumps carry the prvsiyan BIO set, so engine-2-favourable effects are not measurable here.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import production_replay as PR  # noqa: E402
import npx_validation as NV  # noqa: E402
import frontier_study as FS  # noqa: E402

VAL = ROOT / "reports/val"
PANELS = ["enveda-exp002-npx-lib-full", "enveda-exp002-npx-dbdrop-full", "enveda-exp002-val-fold0np-lib-e1",
          "enveda-exp002-val-fold0np-nospec-fs-e1", "enveda-exp002-val-fold0np-dbdrop-e1"]
TRAIN = ROOT / "data/raw/train.parquet"
CACHE = ROOT / "tmp/c027_stack"
FRAG_CELL = ROOT / "EXP/EXP002/children/child-027/frag_cell.py"
E2R2_CELL = ROOT / "EXP/EXP002/children/child-026/e2r2_cell.py"

ICE_ANCHOR = "        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score\n"
GL_DEF = "        _gl = gl_of(_mid)\n"
GL_CALL = "[{}, _gl], [ICE_LAM, GL_LAM], top_n=len(_candidates))"
OLD_ICE = ("        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score\n"
           "            _order = ice_fuse.rerank(_candidates, _keys, _scores, [_form2(s) for s in _candidates], _ice,\n"
           "                                     lam=ICE_LAM, top_n=len(_candidates))\n")
NEW_ICE = ("        elif _ice:   # child-009 (samanyu1808 v14): ICEBERG where GLACIER has no score\n"
           "            _order = gl_fuse.rerank_multi(_candidates, _keys, _scores, [_form2(s) for s in _candidates],\n"
           "                                          [_ice, _e1x], [ICE_LAM, 1.0], top_n=len(_candidates))\n")
FRAG_BRANCH = ("        elif (not _gl and FRAG_GAP.get(_mid)\n"
               "              and not any(v is not None for v in (_ice or {}).values())):   # child-027: v7c FragGap\n"
               "            _order = gl_fuse.rerank_multi(_candidates, _keys, _scores, [_form2(s) for s in _candidates],\n"
               "                                          [FRAG_GAP[_mid]], [0.5], top_n=len(_candidates))\n"
               "            _candidates = [_candidates[i] for i in _order]\n")
E1_DEF = (GL_DEF
          + "        _e1 = E1_SCORES.get(_mid, {}) if (USE_E1 and isinstance(E1_SCORES, dict)) else {}\n"
          + "        _e1 = _e1 if any(v is not None for v in (_e1 or {}).values()) else {}\n"
          + "        if E1_LOCK and _e1 and _first and _engine.get('smiles') and metric_identity(_first[0]) == "
            "metric_identity(_engine['smiles'][0]) == metric_identity(_candidates[0]):\n"
          + "            _e1 = {}\n"
          + "        _e1x = _e1 if E1_ALL else {}\n")
E1_BRANCH = ("        elif (_e1 and not _gl and not any(v is not None for v in (_ice or {}).values())):   # expA72 E1 gap\n"
             "            _terms, _ws = ([_e1, FRAG_GAP[_mid]], [1.0, 0.5]) if (E1_FRAG and FRAG_GAP.get(_mid)) else ([_e1], [1.0])\n"
             "            _order = gl_fuse.rerank_multi(_candidates, _keys, _scores, [_form2(s) for s in _candidates],\n"
             "                                          _terms, _ws, top_n=len(_candidates))\n"
             "            _candidates = [_candidates[i] for i in _order]\n")
FRAG_GAP_BUILD = """
FRAG_GAP = {}
if USE_FRAG:
    for _fm, _fl in PREFUSION_LISTS.items():
        _fi = ICE_SCORES.get(_fm, {}) if isinstance(ICE_SCORES, dict) else {}
        if gl_of(_fm) or any(v is not None for v in (_fi or {}).values()):
            continue
        _fe = ENG.get(_fm) or {}
        _fc = [s for s in dict.fromkeys(list(_fl) + list(_fe.get('smiles', []))) if s and s != 'CCO']
        _fs = FRAG_ALL.get(_fm)
        if _fs is None or len(_fc) < 2:
            continue
        FRAG_GAP[_fm] = {s: float(_fs[s]) for s in _fc if _fs.get(s) is not None}
        FRAG_MISSING[0] += sum(1 for s in _fc if s not in _fs)
json.dump(dict(frag_gap=len(FRAG_GAP), missing=FRAG_MISSING[0]), open(FRAG_COV_PATH, 'w'))
"""
E2R2_APPLY = """
if USE_E2R2:
    _e2k = e2r2_make_key(metric_identity)
    _e2s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _e2rows = []
    for _e2m, _e2v in zip(_e2s.molecule_id, _e2s.smiles):
        _e2new, _e2tag, _ = e2r2_row(_e2v.split(';'), (ENG.get(_e2m) or {}).get('smiles') or [], _e2k)
        E2R2_TAGS[_e2tag] = E2R2_TAGS.get(_e2tag, 0) + 1
        _e2rows.append((_e2m, ';'.join(_e2new)))
    pd.DataFrame(_e2rows, columns=['molecule_id', 'smiles']).to_csv('submission.csv', index=False)
    json.dump(E2R2_TAGS, open(E2R2_TAG_PATH, 'w'))
"""
VARIANTS = {
    "c009r": dict(rel=False, frag=False, e2r2=False, e1=False),
    "c012r": dict(rel=True, frag=False, e2r2=False, e1=False),
    "c026r": dict(rel=True, frag=False, e2r2=True, e1=False),
    "c027r": dict(rel=True, frag=True, e2r2=True, e1=False),
    "e1gap": dict(rel=True, frag=True, e2r2=True, e1=True),
    "e1gap_lock": dict(rel=True, frag=True, e2r2=True, e1=True, lock=True),
    "e1frag": dict(rel=True, frag=True, e2r2=True, e1=True, e1frag=True),
    "e1all_lock": dict(rel=True, frag=True, e2r2=True, e1=True, lock=True, e1all=True),
}
REFERENCE, PRIMARY = "c027r", "e1gap"
SECONDARY = ("e1gap_lock", "e1frag", "e1all_lock")


def _literal(path, name):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def e2r2_source():
    """The two pure functions of child-026's E2R2 cell, verbatim."""
    src = E2R2_CELL.read_text(encoding="utf-8")
    tree = ast.parse(src)
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("e2r2_make_key", "e2r2_row")]
    assert len(keep) == 2
    lines = src.splitlines(keepends=True)
    return "".join("".join(lines[n.lineno - 1:n.end_lineno]) + "\n" for n in keep)


def frag_module():
    src = _literal(FRAG_CELL, "FRAG_SRC")
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / "frag_rescore_v7c.py"
    path.write_text(src, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("frag_rescore_v7c", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, hashlib.sha256(src.encode()).hexdigest()


def cells_for(cfg):
    c = dict(FS.cells_for(rel=150) if cfg["rel"] else PR.source_cells())
    head = (f"USE_FRAG = {cfg['frag']}\nUSE_E1 = {cfg['e1']}\nE1_LOCK = {cfg.get('lock', False)}\n"
            f"E1_FRAG = {cfg.get('e1frag', False)}\nE1_ALL = {cfg.get('e1all', False)}\n")
    for name in ("overlay", "consensus"):
        src = c[name]
        assert src.count(ICE_ANCHOR) == 1 and src.count(GL_DEF) == 1 and src.count(GL_CALL) == 1, name
        src = src.replace(GL_DEF, E1_DEF)
        branches = (E1_BRANCH if cfg["e1"] else "") + (FRAG_BRANCH if cfg["frag"] else "")
        src = src.replace(ICE_ANCHOR, branches + ICE_ANCHOR)
        if cfg.get("e1all"):
            assert src.count(OLD_ICE) == 1
            src = src.replace(GL_CALL, "[{}, _gl, _e1x], [ICE_LAM, GL_LAM, 1.0], top_n=len(_candidates))")
            src = src.replace(OLD_ICE, NEW_ICE)
        c[name] = head + (FRAG_GAP_BUILD if name == "overlay" else "") + src
    c["consensus"] = c["consensus"] + (f"\nUSE_E2R2 = {cfg['e2r2']}\n" + e2r2_source() + E2R2_APPLY)
    return c


def gap_ids(data):
    has = lambda d, m: any(v is not None for v in ((d or {}).get(m) or {}).values())
    return {str(m) for m in data["lab"]["smiles"].index if not has(data["gl"], m) and not has(data["ice"], m)}


def npx_frag(data, panel, frag):
    """Fragment scores for every BASE U PC U ENG candidate of the gap molecules, from the organizer spectra."""
    out = CACHE / f"frag_{panel}.json"
    if out.exists():
        return json.loads(out.read_text())
    manifest, _, _, test, _, info = NV.build_queries(str(TRAIN))
    contract = pd.read_parquet(VAL / "npx_contract/query_manifest.parquet")
    assert NV.manifest_digest(manifest) == NV.manifest_digest(contract), "NPX query manifest differs from the contract"
    by = {str(m): g for m, g in test.groupby("molecule_id", sort=False)}
    res, cache = {}, {}
    for m in sorted(gap_ids(data)):
        g = by.get(m)
        if g is None:
            continue
        c = list(dict.fromkeys(list(data["base"].get(m, [[]])[0]) + list((data["pc"].get(m) or {}).get("pc", []))
                               + list((data["eng"].get(m) or {}).get("smiles", []))))
        c = [s for s in c if s and s != "CCO"]
        spec = [dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                     adduct=r.adduct, prec=float(r.precursor_mz), mode=1 if r.ionization_mode == "positive" else -1)
                for r in g.itertuples()][:16]
        sc = frag.score_molecule(spec, c, cache=cache)
        res[m] = {s: (None if v is None else float(v)) for s, v in zip(c, sc)}
    out.write_text(json.dumps(res))
    return res


def load(panel, frag):
    d = VAL / panel
    if (d / "npx").exists():
        data = PR.load_npx_stage(d / "npx" / "stage_cache")
        fr = npx_frag(data, panel, frag)
    else:
        data = PR.load_stage(d / "stage_cache", "dbdrop" in d.name)
        fr = json.loads((d / "stage_cache" / "frag.json").read_text())
    path = CACHE / f"frag_all_{panel}.json"
    path.write_text(json.dumps({str(k): v for k, v in fr.items()}))
    return data, path


def run(panel, frag):
    data, frag_path = load(panel, frag)
    truth = {m: data["key"](s) for m, s in data["lab"]["smiles"].items()}
    gaps = gap_ids(data)
    out = dict(panel=panel, molecules=len(truth), gap_molecules=len(gaps),
               gap_with_e1=sum(1 for m in gaps if any(v is not None for v in (data["e1"].get(m) or {}).values())))
    rr, lists_by = {}, {}
    for name, cfg in VARIANTS.items():
        cells = cells_for(cfg)
        cov, tags = CACHE / f"cov_{panel}_{name}.json", CACHE / f"e2r2_{panel}_{name}.json"
        for f in (cov, tags):
            f.unlink(missing_ok=True)
        pre = (f"FRAG_ALL = json.load(open(r'{frag_path}'))\nFRAG_MISSING = [0]\nE2R2_TAGS = {{}}\n"
               f"FRAG_COV_PATH = r'{cov}'\nE2R2_TAG_PATH = r'{tags}'\n")
        cells["overlay"] = pre + cells["overlay"]
        sub, _, st = PR.replay(data, "c009", cells)
        lists = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(";")))
        out[name], rr[name] = NV.score_lists(lists, truth, data["key"])
        lists_by[name] = lists
        out[name]["short_lists"] = st["short_lists"]
        out[name]["frag_cov"] = json.loads(cov.read_text()) if cov.exists() else None
        out[name]["e2r2_tags"] = json.loads(tags.read_text()) if tags.exists() else None
    order = list(truth)
    gi = np.array([m in gaps for m in order])
    for name in VARIANTS:
        if name == REFERENCE:
            continue
        ref = REFERENCE if name not in ("c012r", "c026r", "c027r") else "c009r"
        dl, lo, hi = PR.H.bootstrap_delta(rr[name], rr[ref])
        diff = rr[name] - rr[ref]
        out[f"{name}_vs_{ref}"] = dict(delta=dl, ci=[lo, hi], wins=int((diff > 0).sum()), losses=int((diff < 0).sum()),
                                       changed_lists=sum(1 for m in order if lists_by[name][m][:25] != lists_by[ref][m][:25]),
                                       changed_outside_gap=sum(1 for m in order if m not in gaps
                                                               and lists_by[name][m][:25] != lists_by[ref][m][:25]),
                                       gap_delta=float(diff[gi].mean()) if gi.any() else None)
    dl, lo, hi = PR.H.bootstrap_delta(rr["c027r"], rr["c009r"])
    out["c027r_vs_c009r"] = dict(delta=dl, ci=[lo, hi], wins=int((rr["c027r"] > rr["c009r"]).sum()),
                                 losses=int((rr["c027r"] < rr["c009r"]).sum()))
    return out, {k: v.tolist() for k, v in rr.items()}


def main():
    frag, frag_sha = frag_module()
    res, pooled = [], {}
    panels = [p for p in os.environ.get("STACK_PANELS", "").split(",") if p] or PANELS
    for p in panels:
        r, rr = run(p, frag)
        res.append(r)
        print(p, json.dumps({k: (round(v["mrr"], 4) if isinstance(v, dict) and "mrr" in v else None)
                             for k, v in r.items() if k in VARIANTS}), flush=True)
        for k, v in rr.items():
            pooled.setdefault(k, []).extend(v)
    summary = {}
    for name in (PRIMARY,) + SECONDARY:
        a, b = np.asarray(pooled[name]), np.asarray(pooled[REFERENCE])
        below = [r["panel"] for r in res if r[f"{name}_vs_{REFERENCE}"]["ci"][1] < 0]
        summary[name] = dict(pooled_delta=float((a - b).mean()), n=int(len(a)), panels_ci_below_0=below)
        summary[name]["rule_pass"] = bool(summary[name]["pooled_delta"] > 0 and not below)
    p = summary[PRIMARY]
    choice = PRIMARY if p["rule_pass"] else None
    for name in SECONDARY:
        s = summary[name]
        if s["rule_pass"] and s["pooled_delta"] >= (p["pooled_delta"] if p["rule_pass"] else 0.0) + 0.002:
            if choice is None or s["pooled_delta"] > summary[choice]["pooled_delta"]:
                choice = name
    for name in ("c012r", "c026r", "c027r"):
        a, b = np.asarray(pooled[name]), np.asarray(pooled["c009r"])
        summary[name + "_vs_c009r"] = dict(pooled_delta=float((a - b).mean()), n=int(len(a)))
    out = dict(frag_source_sha256=frag_sha, panels=res, pooled=summary, decision=dict(choice=choice))
    if os.environ.get("STACK_RR_OUT"):   # per-instance reciprocal ranks (no identifiers), for split simulations
        Path(os.environ["STACK_RR_OUT"]).write_text(json.dumps(dict(
            panels=[(r["panel"], r["molecules"]) for r in res], rr=pooled)))
    dest = Path(os.environ.get("OUT", VAL / "c027_stack_study.json"))
    dest.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(dict(pooled=summary, decision=out["decision"]), indent=1, default=float))


if __name__ == "__main__":
    main()
