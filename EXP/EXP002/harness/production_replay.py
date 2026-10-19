"""Replay actual c009/c015/c020 ranking cells on cached validation scores.

This is a conditional ranking replay, NOT an end-to-end production validation:
the old dumps used PC_JOIN_N=50, PC_POP_LAM=0 and different upstream models.
No spectra, structures, labels or molecule identifiers are printed. No network,
training, submissions or changes to frozen splits. Notebook IO stays in a temp dir.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "vendor/fork_src"))
try:  # local harness modules; absent inside the npx kernels, which only use load_npx_stage/replay
    import npx_harness as H
    import fusion_core
except ImportError:
    H = fusion_core = None

NOTEBOOK = ROOT / "EXP/EXP002/kernels/c020_c015_e1pc/enveda-exp002-c020-c015-e1pc.ipynb"
DEFAULTS = {c: ROOT / "reports/val" / f"enveda-exp002-val-fold0np-{d}" / "stage_cache"
            for c, d in (("lib", "lib"), ("nospec", "nospec-fs"), ("dbdrop", "dbdrop"))}
OLD_PC_IF = "if p and p.get('pc_form') and ice:"
NEW_PC_IF = "if p and p.get('pc_form') and ice and not e1_covered(p, E1_SCORES.get(str(m), {})):"


def e1_covered(p, scores):
    """Only preserve the single-pass order when E1 supplied >=2 finite scores."""
    values = [scores.get(s) for s in p.get("pc", [])] if isinstance(scores, dict) else []
    return bool(sum(isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x)
                    for x in values) >= 2)


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source_cells(path=NOTEBOOK):
    nb = json.loads(path.read_text(encoding="utf-8"))
    code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    def one(marker):
        matches = [s for s in code if marker in s]
        if len(matches) != 1:
            raise ValueError(f"Expected one notebook cell for {marker!r}; found {len(matches)}")
        return matches[0]
    stage = one("def gl_of(m):")
    # Exclude inference runners. Keep notebook arithmetic verbatim.
    helpers = stage[stage.index("def gl_of(m):"):stage.index("# ---- child-020:")]
    cross = stage[stage.index("# ---- child-015:"):stage.index("for m in list(BASE):")]
    within = stage[stage.index("for m in list(BASE):"):]
    merge = one("def promote(")
    merge = merge[:merge.index("samp = pd.read_csv")]
    return dict(helpers=helpers, cross=cross, within=within, merge=merge,
                fuse=one("def fuse2("), metric=one("def canonicalize_smiles_to_ik14("),
                overlay=one("def metric_fusion("), consensus=one("def consensus_backfill("))


def load_stage(stage, drop=False):
    from rdkit import RDLogger
    RDLogger.DisableLog("rdApp.*")
    load = lambda n: json.loads((stage / f"{n}.json").read_text()) if (stage / f"{n}.json").exists() else {}
    base, pc, eng, ice, gl, e1, meta = (load(n) for n in ("base", "pc", "eng", "ice", "gl", "e1", "meta"))
    lab = pd.read_csv(stage / "val_labels.csv", dtype={"molecule_id": str}).set_index("molecule_id")
    cache = H.key_cache(stage, H._dump_smiles(base, pc, eng, lab))
    def key(s):
        if s not in cache:
            cache[s] = H._taut_key(s)
        return cache[s]
    if drop:
        base, eng = H._drop_truth(base, eng, lab, key)
    pop_path = stage.parent / "pool_pop.npy"
    if not pop_path.exists():
        raise ValueError("Production popularity replay needs pool_pop.npy")
    pop = np.load(pop_path)
    prepared = {}
    for m, v in base.items():
        if len(v) != 6:
            raise ValueError("Expected raw, pre-popularity six-field base cache")
        smis, keys, scs, forms = list(v[0]), list(v[1]), list(v[3]), list(v[4])
        if len(scs) > 1:
            smis, keys, scs, forms, _ = fusion_core.popularity_reorder(
                smis, keys, scs, forms, v[5], pop, 0.15)
        prepared[str(m)] = [smis, keys, v[2], scs, forms]
    return dict(base=prepared, pc=pc, eng=eng, ice=ice, gl=gl, e1=e1, key=key,
                lab=lab, meta=meta, stage=stage,
                ice_fuse=load_module(stage.parent / "fwd/fuse.py", "replay_ice"),
                gl_fuse=load_module(stage.parent / "fwd/gl_fuse.py", "replay_gl"))


def load_npx_stage(stage):
    """Stage dump of an npx kernel (EXP/EXP002/kernels/npx_*): base is the post-popularity five-field list exactly as
    the ranking cells saw it; dbdrop purges already happened upstream (no truth dropping here). score_key/metric_key
    hold the kernel's own chem.score_key and official metric keys for every dumped SMILES; dreams the mass tail."""
    stage = Path(stage)
    def load(n):
        path = stage / f"{n}.json"
        if not path.exists():
            raise FileNotFoundError(f"npx stage dump lacks {n}.json")
        return json.loads(path.read_text(encoding="utf-8"))
    base, pc, eng, ice, gl, e1, meta = (load(n) for n in ("base", "pc", "eng", "ice", "gl", "e1", "meta"))
    score_map, metric_map, dreams = load("score_key"), load("metric_key"), load("dreams")
    prepared = {}
    for m, v in base.items():
        if len(v) != 5:
            raise ValueError("Expected the five-field post-popularity base cache of an npx dump")
        prepared[str(m)] = [list(v[0]), list(v[1]), v[2], list(v[3]), list(v[4])]
    lab = pd.read_csv(stage / "val_labels.csv", dtype={"molecule_id": str}).set_index("molecule_id")

    def score_key(s):
        return score_map[s]   # KeyError = the dump is incomplete; never substitute another key function

    def key(s):
        if s not in metric_map:
            import npx_validation
            metric_map[s] = npx_validation.canonicalize_smiles_to_ik14(s)
        return metric_map[s]
    fwd = stage.parent / "fwd"
    tag = hashlib.sha256(str(stage.resolve()).encode()).hexdigest()[:8]
    return dict(base=prepared, pc=pc, eng=eng, ice=ice, gl=gl, e1=e1, key=key, score_key=score_key, dreams=dreams,
                lab=lab, meta=meta, stage=stage,
                ice_fuse=load_module(fwd / "fuse.py", f"npx_ice_{tag}"),
                gl_fuse=load_module(fwd / "gl_fuse.py", f"npx_gl_{tag}"))


def replay(data, variant, cells=None, observer=None):
    """Execute the production ranking cells; return local predictions and aggregate stage stats.

    c021_singlepass is an unsubmitted experiment: skip the second PubChem-only
    within-formula pass when E1 is covered. Other lists/gates are unchanged.
    observer(stage, namespace), when supplied, is read-only diagnostic instrumentation.
    It runs inside the temporary replay directory; it must not mutate the namespace.
    """
    if variant not in {"c009", "c015", "c020", "c021_singlepass"}:
        raise ValueError(variant)
    import rdkit
    assert rdkit.__version__ == "2026.03.3", "Metric runtime mismatch"
    cells = cells or source_cells()
    ns = dict(np=np, pd=pd, json=json, os=os, time=time, rdkit=rdkit,
              BASE=copy.deepcopy(data["base"]), PC=copy.deepcopy(data["pc"]), ENG=copy.deepcopy(data["eng"]),
              ICE_SCORES=data["ice"], GL_SCORES=data["gl"], E1_SCORES=data["e1"],
              C20_W_E1=1.0 if variant in {"c020", "c021_singlepass"} else 0.0,
              ice_fuse=data["ice_fuse"], gl_fuse=data["gl_fuse"],
              e1_covered=e1_covered, chem=SimpleNamespace(score_key=data.get("score_key", data["key"])),
              BASE_ICE=False, ICE_PC=True, ICE_LAM=1.0, GL_LAM=1.0, TOPN=60,
              LIB_TAU=0.9, REL_TH=600.0, SLOTS_AGG=[2, 4, 6, 8, 10], SLOTS_GENTLE=[4, 8, 12, 16, 20],
              ice_stats=dict(molecules=0, changed_top25=0, changed_top1=0), gl_stats={}, T0=time.time(),
              te=pd.DataFrame({"molecule_id": list(data["lab"].index)}),
              sha256=lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest())
    ns["BASE_TAIL_CANDIDATES"] = {str(m): list(v[0]) for m, v in ns["BASE"].items()}
    initial_pc = {m: list(p.get("pc", [])) for m, p in ns["PC"].items()}
    previous = Path.cwd()
    ROOT.joinpath("tmp").mkdir(exist_ok=True)
    # Do not parallelize replays within one Python process (cwd is process-global).
    with tempfile.TemporaryDirectory(prefix="ranking_replay_", dir=ROOT / "tmp") as tmp:
        try:
            os.chdir(tmp)
            captured = io.StringIO()
            with contextlib.redirect_stdout(captured):
                exec(compile(cells["helpers"], "notebook_helpers", "exec"), ns)
                if variant != "c009":
                    exec(compile(cells["cross"], "notebook_cross", "exec"), ns)
                    if ns["C15_STATS"]["errors"]:
                        raise ValueError("Cross-formula reorder failed")
                cross_pc = {m: list(p.get("pc", [])) for m, p in ns["PC"].items()}
                if observer is not None:
                    observer("pc_cross", ns)
                within = cells["within"]
                if variant == "c021_singlepass":
                    assert within.count(OLD_PC_IF) == 1
                    within = within.replace(OLD_PC_IF, NEW_PC_IF)
                exec(compile(within, "notebook_within", "exec"), ns)
                final_pc = {m: list(p.get("pc", [])) for m, p in ns["PC"].items()}
                if observer is not None:
                    observer("pc_within", ns)
                exec(compile(cells["merge"], "notebook_merge", "exec"), ns)
                ns["sub"].to_csv("submission.csv", index=False)
                if observer is not None:
                    observer("merge", ns)
                merge_stats = dict(ns["stats"])
                exec(compile(cells["fuse"], "notebook_fuse", "exec"), ns)
                if observer is not None:
                    observer("legacy_fusion", ns)
                exec(compile(cells["metric"], "notebook_metric", "exec"), ns)
                # Cache the same pinned metric key; composition remains the notebook's function.
                ns["canonicalize_smiles_to_ik14"] = data["key"]
                if "identity_cache" in data:
                    ns["metric_identity"] = data["identity_cache"]
                else:
                    data["identity_cache"] = ns["metric_identity"]
                before = pd.read_csv("submission.csv", dtype={"molecule_id": str})
                revised = []
                for row in before.itertuples(index=False):
                    m = str(row.molecule_id)
                    old = str(row.smiles).split(";")
                    extras = list(ns["FUSION_OVERFLOW"].get(m, [])) + ns["BASE_TAIL_CANDIDATES"].get(m, [])
                    extras += (ns["ENG"].get(m) or {}).get("smiles", [])
                    extras += (ns["PC"].get(m) or {}).get("pc", [])
                    new = ns["safe_extend"](old, extras)
                    dreams = (data.get("dreams") or {}).get(m) or []
                    if len(new) < 25 and dreams:   # npx dumps: the notebook's DreaMS mass tail, same condition
                        new = ns["safe_extend"](new, dreams)
                    ns["assert_monotone"](old, new)
                    revised.append((m, ";".join(new)))
                pd.DataFrame(revised, columns=["molecule_id", "smiles"]).to_csv("submission.csv", index=False)
                if observer is not None:
                    observer("metric_tail", ns)
                exec(compile(cells["overlay"], "notebook_overlay", "exec"), ns)
                if observer is not None:
                    observer("metric_fusion", ns)
                exec(compile(cells["consensus"], "notebook_consensus", "exec"), ns)
                if observer is not None:
                    observer("consensus", ns)
                result = pd.read_csv("submission.csv", dtype={"molecule_id": str})
            if "failed" in captured.getvalue().lower():
                raise RuntimeError("A notebook ranking stage failed; raw diagnostics suppressed")
        finally:
            os.chdir(previous)
    assert result.molecule_id.is_unique and set(result.molecule_id) == set(data["lab"].index)
    stats = dict(merge=merge_stats,
                 cross_top1_changed=sum(cross_pc[m][:1] != initial_pc[m][:1] for m in initial_pc),
                 second_pass_top1_changed=sum(final_pc[m][:1] != cross_pc[m][:1] for m in cross_pc),
                 e1_covered_molecules=sum(e1_covered(p, data["e1"].get(str(m), {})) for m, p in data["pc"].items()),
                 short_lists=int((result.smiles.str.split(";").map(len) < 25).sum()))
    return result, final_pc, stats


def reciprocal_ranks(data, lists):
    key = data["key"]
    return np.asarray([next((1.0 / i for i, s in enumerate(lists.get(m, [])[:25], 1)
                            if key(s) == key(data["lab"].loc[m, "smiles"])), 0.0)
                       for m in data["lab"].index])


def summary(rr, reference):
    delta, lo, hi = H.bootstrap_delta(rr, reference)
    return dict(mrr=float(rr.mean()), top1=float((rr == 1).mean()), delta=delta, ci=[lo, hi],
                wins=int((rr > reference).sum()), losses=int((rr < reference).sum()))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    for c, default in DEFAULTS.items():
        ap.add_argument(f"--{c}", type=Path, default=default)
    ap.add_argument("--classes", nargs="+", choices=list(DEFAULTS), default=list(DEFAULTS))
    ap.add_argument("--out", type=Path, default=ROOT / "reports/val/production_replay_gm.json")
    args = ap.parse_args(argv)
    cells = source_cells()
    output = dict(notebook_sha256=hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest(),
                  qualification="Conditional cached-score ranking replay; upstream feature/candidate parity NOT established; DreaMS tail unavailable",
                  classes={})
    for cls in args.classes:
        data = load_stage(getattr(args, cls), cls == "dbdrop")
        rr, pc_rr, predictions, details = {}, {}, {}, {}
        for variant in ("c009", "c015", "c020", "c021_singlepass"):
            sub, pc, st = replay(data, variant, cells)
            predictions[variant] = dict(zip(sub.molecule_id, sub.smiles.str.split(";")))
            rr[variant] = reciprocal_ranks(data, predictions[variant])
            pc_rr[variant] = reciprocal_ranks(data, pc)
            details[variant] = st
            print(f"Completed {cls}/{variant}", flush=True)
        result = dict(n=len(data["lab"]), e1_present=bool(data["e1"]),
                      upstream_cfg=data["meta"].get("cfg", {}), variants={})
        for v in rr:
            result["variants"][v] = dict(vs_c009=summary(rr[v], rr["c009"]),
                vs_c020=summary(rr[v], rr["c020"]), pc_mrr=float(pc_rr[v].mean()), **details[v],
                prediction_top1_changes_vs_c020=sum(predictions[v][m][:1] != predictions["c020"][m][:1]
                                                   for m in data["lab"].index))
            print(cls, v, json.dumps(result["variants"][v]), flush=True)
        output["classes"][cls] = result
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(output, indent=2), encoding="utf-8")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print("Aggregate report:", args.out)


if __name__ == "__main__":
    main()
