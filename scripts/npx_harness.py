"""NPX harness: LB-predicting replay on enveda-np-examples (timsTOF natural products) under three masks.

Masks (scenario names from dmitriigluzdov/casmi26-natural-product-panel-benchmark):
  lib     reference_in_other_libraries    the molecule's NP-example spectra hidden; other libraries stay
  nospec  structure_in_pool_no_reference  every reference spectrum hidden; structure stays in the pool
  dbdrop  structure_removed_from_pool     every spectrum and the pool entry hidden (PubChem-only answer)

Modes
  panel   CPU replay over the panel tables (main channel + PubChem window). Seconds per variant.
  stages  replay of fusion_core.build_submission over stage dumps of a VALIDATION kernel run
          (base / pc / eng / ice / gl / frag json + val_labels.csv), e.g. the fold-safe fold0_np slice.

Each variant is one dict of knobs; the first variant is the reference for paired bootstrap deltas.
Output: JSON with per-mask MRR@25, top-1, delta vs reference with 95% CI, and the class-weighted mix.
No competition spectra are printed.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "external" / "np_panel"
MASKS = {"lib": "reference_in_other_libraries", "nospec": "structure_in_pool_no_reference",
         "dbdrop": "structure_removed_from_pool"}
# Test class shares are unknown; ~40% of hidden-test answers are outside the train+COCONUT pool (public lineage
# analysis). Override with --mix.
DEFAULT_MIX = {"lib": 0.3, "nospec": 0.3, "dbdrop": 0.4}

PANEL_DEFAULTS = dict(
    POP_MU=0.15,          # main-list popularity weight (pool candidates only)
    TOPN=60,
    PC_N1=5000,           # PubChem shortlist by partial FPNet score
    PC_POP_UNION=200,     # most documented window rows always shortlisted
    PC_POP_LAM=0.25,      # PubChem-channel popularity weight
    PC_PATENT_LAM=0.0,
    LIB_TAU=0.9,          # lib_max >= LIB_TAU: list untouched
    SLOTS="gentle",       # none | gentle | agg
    PROMOTE_S=None,       # promote best PubChem proposal to rank 1 when S > this ...
    PROMOTE_POP=None,     # ... and its popularity >= this
    EARLY_S=None,         # aggressive slots when S > this
)
SLOTS = {"gentle": [4, 8, 12, 16, 20], "agg": [2, 4, 6, 8, 10], "none": []}


def rr(lst: list, truth) -> float:
    for j, x in enumerate(lst[:25]):
        if x == truth:
            return 1.0 / (j + 1)
    return 0.0


def bootstrap_delta(a: np.ndarray, b: np.ndarray, n: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    d = a - b
    rng = np.random.default_rng(seed)
    bs = d[rng.integers(0, len(d), (n, len(d)))].mean(1)
    return float(d.mean()), float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))


# ---------------------------------------------------------------- panel mode

class Panel:
    def __init__(self, root: Path = PANEL) -> None:
        self.panel = pd.read_parquet(root / "panel.parquet")
        self.mols = list(self.panel.molecule.astype(str))
        main = pd.read_parquet(root / "main_candidates.parquet")
        main["molecule"] = main.molecule.astype(str)
        self.main = {}
        for scen, g in main.groupby("scenario", observed=True):
            tag = next(k for k, v in MASKS.items() if v == scen)
            self.main[tag] = {m: gg.sort_values("rank") for m, gg in g.groupby("molecule", observed=True)}
        pc = pd.read_parquet(root / "pubchem_candidates.parquet")
        pc = pc[np.isfinite(pc.fpnet_score)].copy()
        pc["molecule"] = pc.molecule.astype(str)
        pc["ident"] = np.where(pc.scorer_key != "", pc.scorer_key, pc.connectivity)
        self.pc = {m: g.reset_index(drop=True) for m, g in pc.groupby("molecule", observed=True)}

    def main_list(self, g: pd.DataFrame, c: dict) -> list:
        g = g.drop_duplicates("candidate_key").head(c["TOPN"])
        if g.empty:
            return []
        s = g.ranker_score.to_numpy(np.float64)
        z = (s - s.mean()) / (s.std() + 1e-9)
        isg = g.pool_row.to_numpy() < 0
        f = z + c["POP_MU"] * np.where(isg, 0.0, g.popularity.to_numpy(np.float64))
        order = np.empty(len(g), np.int64)
        pi = np.where(~isg)[0]
        order[isg] = np.where(isg)[0]
        order[~isg] = pi[np.argsort(-f[pi], kind="stable")]
        keys = np.where(g.is_truth.to_numpy(), "TRUTH", g.candidate_key.to_numpy())
        return [keys[i] for i in order][:25]

    def pc_list(self, m: str, c: dict, truth_in_pool: bool) -> tuple[list, float | None, float]:
        g = self.pc.get(m)
        if g is None or g.empty:
            return [], None, 0.0
        n = len(g)
        part = g.partial_score.to_numpy(np.float64)
        pop = (g.log_substances + g.log_pubmed).to_numpy(np.float64)
        short = np.arange(n) if n <= c["PC_N1"] else np.argpartition(-part, c["PC_N1"] - 1)[: c["PC_N1"]]
        k = min(c["PC_POP_UNION"], n)
        if k > 0:
            short = np.union1d(short, np.argpartition(-pop, k - 1)[:k])
        f = g.fpnet_score.to_numpy(np.float64)[short]
        z = (f - f.mean()) / (f.std() + 1e-9)
        sc = z + c["PC_POP_LAM"] * pop[short] + c["PC_PATENT_LAM"] * g.log_patents.to_numpy(np.float64)[short]
        excl = g.in_pool.to_numpy()[short]
        truth = g.is_truth.to_numpy()[short]
        if not truth_in_pool:
            excl = excl & ~truth
        ident = g.ident.to_numpy()[short]
        lst, seen, top_sc, top_pop = [], set(), None, 0.0
        for i in np.argsort(-sc, kind="stable"):
            if ident[i] in seen:
                continue
            seen.add(ident[i])
            if excl[i]:
                continue
            if top_sc is None:
                top_sc, top_pop = float(sc[i]), float(pop[short][i])
            lst.append("TRUTH" if truth[i] else ident[i])
            if len(lst) >= 25:
                break
        return lst, top_sc, top_pop

    @staticmethod
    def merge(base: list, pc: list, slots: list, n: int = 25) -> list:
        bk = set(base)
        pcs = [x for x in pc if x not in bk]
        out, bi, pj = [], 0, 0
        for pos in range(1, n + 1):
            if pos in slots and pj < len(pcs):
                out.append(pcs[pj]); pj += 1
            elif bi < len(base):
                out.append(base[bi]); bi += 1
            elif pj < len(pcs):
                out.append(pcs[pj]); pj += 1
        return out

    def final(self, mask: str, m: str, c: dict) -> list:
        g = self.main[mask].get(m)
        base = self.main_list(g, c) if g is not None else []
        lib_max = float(g.lib_max.iloc[0]) if g is not None and len(g) else 0.0
        if lib_max >= c["LIB_TAU"] or c["SLOTS"] == "none":
            return base
        lst, s, p = self.pc_list(m, c, truth_in_pool=(mask != "dbdrop"))
        if not lst:
            return base
        slots = SLOTS[c["SLOTS"]]
        if c["EARLY_S"] is not None and s is not None and s > c["EARLY_S"]:
            slots = SLOTS["agg"]
        if (c["PROMOTE_S"] is not None and s is not None and s > c["PROMOTE_S"]
                and (c["PROMOTE_POP"] is None or p >= c["PROMOTE_POP"])):
            usual = self.merge(base, lst, slots)
            return ([lst[0]] + [x for x in usual if x != lst[0]])[:25]
        return self.merge(base, lst, slots)

    def score(self, c: dict) -> dict[str, np.ndarray]:
        return {mask: np.array([rr(self.final(mask, m, c), "TRUTH") for m in self.mols]) for mask in MASKS}


# ---------------------------------------------------------------- stages mode

def _taut_key(smi: str):
    """Tautomer-canonical InChIKey14 (the metric key). Module-level so a process pool can run it."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.MolStandardize import rdMolStandardize
    RDLogger.DisableLog("rdApp.*")
    try:
        return Chem.MolToInchiKey(rdMolStandardize.TautomerEnumerator().Canonicalize(Chem.MolFromSmiles(smi)))[:14]
    except Exception:
        return None


def _dump_smiles(base: dict, pc: dict, eng: dict, lab: pd.DataFrame) -> set:
    out = set(lab.smiles.astype(str))
    for v in base.values():
        out.update(x for x in v[0] if isinstance(x, str))
    for v in pc.values():
        out.update(x for x in (v.get("pc") or []) if isinstance(x, str))
    for v in eng.values():
        out.update(x for x in (v.get("smiles") or []) if isinstance(x, str))
    return out


def key_cache(stage_dir: Path, smiles: set, workers: int = 4) -> dict:
    """Metric keys for every SMILES in a dump, computed in parallel once and cached next to the dump."""
    path = stage_dir.parent / "tautomer_keys.json"
    cache = json.loads(path.read_text()) if path.exists() else {}
    todo = sorted(s for s in smiles if s not in cache)
    if todo:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for s_, k in zip(todo, ex.map(_taut_key, todo, chunksize=64)):
                cache[s_] = k
        path.write_text(json.dumps(cache))
    return cache


def score_stages(stage_dir: Path, variants: list[dict], fork_src: Path, drop_truth: bool = False,
                 mask: str = "all") -> list[dict[str, np.ndarray]]:
    """Replay fusion_core on one validation run. Returns one {mask: rr-array} per variant.

    drop_truth=True removes the true structure (tautomer metric key) from the engine-1 base lists and the engine-2
    lists before the replay, so only the PubChem channel can return it: the dbdrop class, for a run built with
    EXP/EXP002/patches/build_val_kernel.py dbdrop (PubChem channel told the held-out keys are not in the pool)."""
    sys.path.insert(0, str(fork_src))
    import fusion_core  # noqa: E402
    from rdkit import Chem
    from rdkit.Chem.MolStandardize import rdMolStandardize
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula

    taut = rdMolStandardize.TautomerEnumerator()
    cache: dict[str, str | None] = {}

    def key(s: str) -> str | None:
        if s not in cache:
            try:
                cache[s] = Chem.MolToInchiKey(taut.Canonicalize(Chem.MolFromSmiles(s)))[:14]
            except Exception:
                cache[s] = None
        return cache[s]

    def formula(s: str) -> str:
        try:
            return CalcMolFormula(Chem.MolFromSmiles(s))
        except Exception:
            return s

    load = lambda n: json.loads((stage_dir / f"{n}.json").read_text()) if (stage_dir / f"{n}.json").exists() else {}
    base, pc, eng, ice, gl, frag, meta = (load(n) for n in ("base", "pc", "eng", "ice", "gl", "frag", "meta"))
    lab = pd.read_csv(stage_dir / "val_labels.csv").set_index("molecule_id")
    fuse_mods = {}
    for name in ("fuse", "gl_fuse"):
        p = stage_dir.parent / "fwd" / f"{name}.py"
        if p.exists():
            sys.path.insert(0, str(p.parent))
            fuse_mods[name] = __import__(name)
    pool_pop = None
    pp = stage_dir.parent / "pool_pop.npy"
    if pp.exists():
        pool_pop = np.load(pp)
    pool_np = None
    pn = stage_dir.parent / "pool_np.npy"
    if not pn.exists():
        pn = ROOT / "data" / "external" / "pop_prior" / "pool_np.npy"
    if pn.exists():
        pool_np = np.load(pn)
    cache.update(key_cache(stage_dir, _dump_smiles(base, pc, eng, lab)))
    if drop_truth:
        nb, ne = _drop_truth(base, eng, lab, key)
        base = nb
        if drop_truth != "base":                    # "base": engine-2-only class (truth stays in engine-2 lists)
            eng = ne
    order = meta.get("mol_order") or list(lab.index)
    sample = meta.get("sample_ids") or list(lab.index)
    out = []
    for cfg in variants:
        sub, _ = fusion_core.build_submission(base, pc, eng, ice, gl, cfg, order, sample,
                                              ice_fuse=fuse_mods.get("fuse"), gl_fuse=fuse_mods.get("gl_fuse"),
                                              score_key=key, formula=formula, log=lambda *a: None,
                                              pool_pop=pool_pop, frag_scores=frag, pool_np=pool_np)
        vals = []
        for mid, smiles in zip(sub.molecule_id, sub.smiles):
            t = key(lab.smiles[mid])
            vals.append(next((1.0 / i for i, s in enumerate(smiles.split(";"), 1) if key(s) == t), 0.0))
        out.append({mask: np.array(vals)})
    return out


def _drop_truth(base: dict, eng: dict, lab: pd.DataFrame, key) -> tuple[dict, dict]:
    """Copy of base / eng with every candidate whose metric key equals the label's removed (all parallel lists)."""
    nb, ne = {}, {}
    for mid, v in base.items():
        t = key(lab.smiles[mid]) if mid in lab.index else None
        smis = v[0]
        keep = [i for i, s_ in enumerate(smis) if t is None or key(s_) != t]
        nb[mid] = [[x[i] for i in keep] if isinstance(x, list) and len(x) == len(smis) else x for x in v]
    for mid, e in eng.items():
        t = key(lab.smiles[mid]) if mid in lab.index else None
        smis = e.get("smiles", [])
        keep = [i for i, s_ in enumerate(smis) if t is None or key(s_) != t]
        ne[mid] = {k: ([x[i] for i in keep] if isinstance(x, list) and len(x) == len(smis) else x)
                   for k, x in e.items()}
    return nb, ne


# ---------------------------------------------------------------- report

def report(names: list[str], scores: list[dict[str, np.ndarray]], mix: dict[str, float]) -> list[dict]:
    ref = scores[0]
    rows = []
    for name, sc in zip(names, scores):
        row = {"variant": name}
        mixed = 0.0
        for mask, v in sc.items():
            d, lo, hi = bootstrap_delta(v, ref[mask])
            row[mask] = dict(mrr25=round(float(v.mean()), 4), top1=round(float((v == 1).mean()), 4),
                             delta=round(d, 4), ci=[round(lo, 4), round(hi, 4)], n=int(len(v)))
            mixed += mix.get(mask, 0.0) * float(v.mean())
        if all(m in sc for m in mix):
            row["mix"] = round(mixed, 4)
        rows.append(row)
    return rows


def print_table(rows: list[dict]) -> None:
    masks = [k for k in rows[0] if k not in ("variant", "mix")]
    print(f"{'variant':<34}" + "".join(f"{m:>26}" for m in masks) + ("   mix" if "mix" in rows[0] else ""))
    for r in rows:
        cells = "".join(f"{r[m]['mrr25']:>8.4f} ({r[m]['delta']:+.3f} [{r[m]['ci'][0]:+.3f},{r[m]['ci'][1]:+.3f}])"
                        .rjust(26) for m in masks)
        print(f"{r['variant']:<34}{cells}" + (f"  {r['mix']:.4f}" if "mix" in r else ""))


# One-knob children of the v18 fork. The reference (alpha 0.6) is already public at 0.433.
_ALPHA_KERNEL = {
    "same with fusion off": "rafiurrahman01/enveda-exp002-c001a-alpha0p0",
    "same alpha 0.2": "rafiurrahman01/enveda-exp002-c001a-alpha0p2",
    "same alpha 0.4": "rafiurrahman01/enveda-exp002-c001a-alpha0p4",
}


def decide(rows: list[dict]) -> dict:
    """Pick a submit only when some variant beats row 0 and the paired CI excludes 0.

    A higher point estimate whose interval includes 0 is a hold: the public board moves by about 0.02
    by chance, and this slice is the evidence we have. Variants without a built kernel are named, not submitted.
    """
    if not rows:
        return {"action": "hold", "reason": "no rows", "kernel": None, "variant": None}
    mask = "all" if "all" in rows[0] else next(k for k in rows[0] if k not in ("variant", "mix"))
    ref = rows[0]
    beats = [r for r in rows[1:] if r.get(mask, {}).get("ci", [0, 0])[0] > 0]
    if not beats:
        return {"action": "hold", "reason": "no variant beats the reference with a CI above 0",
                "kernel": None, "variant": ref["variant"], "mask": mask,
                "mrr25": ref[mask]["mrr25"]}
    winner = max(beats, key=lambda r: (r[mask]["mrr25"], r[mask]["top1"]))
    kernel = _ALPHA_KERNEL.get(winner["variant"])
    cell = winner[mask]
    base = {"variant": winner["variant"], "mask": mask, "mrr25": cell["mrr25"], "top1": cell["top1"],
            "delta": cell["delta"], "ci": cell["ci"], "kernel": kernel}
    if kernel is None:
        return {**base, "action": "hold",
                "reason": "best variant has no built kernel; do not submit the reference again"}
    return {**base, "action": "submit",
            "reason": "paired CI vs the reference is entirely above 0",
            "command": (
                "kaggle competitions submit -c enveda-CASMI26-molecule-id-mass-spectra "
                f"-k {kernel} -f submission.csv -v <pushed version> "
                f"-m \"exp002 child-001 {winner['variant']}\""
            )}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["panel", "stages"])
    ap.add_argument("--variants", type=Path, required=True, help='JSON: [{"name": ..., "cfg": {...}}, ...]')
    ap.add_argument("--stage-dir", type=Path, help="stages mode: folder with base.json ... val_labels.csv")
    ap.add_argument("--fork-src", type=Path, default=ROOT / "vendor" / "fork_src")
    ap.add_argument("--mix", type=str, default=json.dumps(DEFAULT_MIX))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--drop-truth", action="store_true",
                    help="stages mode: remove the truth from engine lists (dbdrop class; needs a dbdrop-built run)")
    ap.add_argument("--drop-truth-base", action="store_true",
                    help="stages mode: remove the truth from engine-1 lists only (eng2only class)")
    ap.add_argument("--mask", default=None, help="stages mode: result key (default all, or dbdrop with --drop-truth)")
    args = ap.parse_args(argv)
    variants = json.loads(args.variants.read_text(encoding="utf-8"))
    names = [v["name"] for v in variants]
    mix = json.loads(args.mix)
    if args.mode == "panel":
        P = Panel()
        scores = [P.score({**PANEL_DEFAULTS, **v.get("cfg", {})}) for v in variants]
    else:
        if not args.stage_dir:
            ap.error("--stage-dir is required in stages mode")
        scores = score_stages(args.stage_dir, [v.get("cfg", {}) for v in variants], args.fork_src,
                              drop_truth="base" if args.drop_truth_base else args.drop_truth,
                              mask=args.mask or ("eng2only" if args.drop_truth_base else
                                                 ("dbdrop" if args.drop_truth else "all")))
        mix = {}
    rows = report(names, scores, mix)
    print_table(rows)
    decision = decide(rows)
    print("DECISION", decision["action"], decision.get("variant"), decision.get("kernel") or "", flush=True)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(dict(mode=args.mode, mix=mix, variants=variants, rows=rows,
                                            decision=decision), indent=1),
                            encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
