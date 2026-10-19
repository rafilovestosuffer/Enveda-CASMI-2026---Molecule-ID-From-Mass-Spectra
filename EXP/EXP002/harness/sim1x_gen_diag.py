"""expA128: class-3 generator recall on a fame-light NP set: ahmedberatozer's sim1x out-of-fold engine-1 run
(ahmedberatozer/casmi26-sim1x-oof, regime c3 = structure removed from the pool and its spectra hidden; fold nplib = public
NP-library structures held out of FPNet A / B, fe_D and D2). Diagnostic only (counts, no SMILES or labels printed).

For a fixed random sample of nplib c3 truths T (seed 2026, n = SIM1X_N, default 400): search all other training
structures for POTENTIAL PARENTS P from which casmi.derive (engine 1's own rule set, <= 2 steps, tol 0.004 Da, <= 400
products) builds T. Prefilter as expA81: Morgan-2 Tanimoto(P, T) >= 0.5, top 40, and a transform combination matching
mass(T) - mass(P). Compared with what engine 1 actually generated in sim1x (truth_gen):
  recovered            engine 1 generated T
  reachable, missed    a library parent exists, engine 1 did not generate T  -> parent choice / caps
  unreachable          no parent within 2 rule steps                         -> new transforms or real de novo
Also: nearest-neighbour Tanimoto of every T to the library (how close the closest known structure is).

    .venv/Scripts/python.exe EXP/EXP002/harness/sim1x_gen_diag.py
Output: reports/val/sim1x_gen_diag.json (aggregates); per-query parent keys only to tmp/ (SIM1X_PARENTS_OUT).
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tmp/casmi_code"))
import npx_validation as NV  # noqa: E402
from casmi import derive  # noqa: E402


def _check(job):
    import sys as _s
    _s.path.insert(0, str(ROOT / "tmp/casmi_code")); _s.path.insert(0, str(HERE))
    from casmi import derive as _d
    import npx_validation as _NV
    from rdkit import RDLogger as _RL
    _RL.DisableLog("rdApp.*")
    q, tk, cand = job
    n, best, found = 0, 0.0, []
    for psmi, d, tan in cand:
        pk = _NV.canonicalize_smiles_to_ik14(psmi)
        if pk == tk:
            continue                         # metric-equivalent of the truth: not a parent
        prods = _d.derive(psmi, d, tol=0.004, max_steps=2, max_per_analog=400)
        hit = [i for i, p in enumerate(prods) if _NV.canonicalize_smiles_to_ik14(p) == tk]
        if hit:
            n += 1
            best = max(best, tan)
            found.append((pk, round(tan, 3), hit[0]))
    return q, n, best, found


def main():
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog("rdApp.*")
    t0 = time.time()
    n_s = int(os.environ.get("SIM1X_N", "400"))
    fold = os.environ.get("SIM1X_FOLD", "nplib")
    q = pd.read_parquet(ROOT / "external/sim1x_oof/sim1x_oof_np_nplib.parquet",
                        columns=["ug", "sid", "fold", "regime", "truth_gen", "truth_rank", "n_gen", "lib_max", "top_sim"])
    q = q[(q.fold == fold) & (q.regime == "c3")].reset_index(drop=True)
    rng = np.random.default_rng(2026)
    q = q.iloc[np.sort(rng.choice(len(q), size=min(n_s, len(q)), replace=False))].reset_index(drop=True)
    st = pd.read_parquet(ROOT / "data/external/v2pool/train_structs.parquet", columns=["sid", "smiles", "mass"])
    assert (st.sid.values == np.arange(len(st))).all()
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fps, ok = [], np.zeros(len(st), bool)
    for i, s in enumerate(st.smiles.values):
        m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
        if m is None:
            fps.append(gen.GetFingerprint(Chem.MolFromSmiles("C")))
            continue
        fps.append(gen.GetFingerprint(m)); ok[i] = True
    mass = st.mass.values.astype(float)
    smis = st.smiles.values
    print(f"library structures fingerprinted {ok.sum()} / {len(st)} in {time.time() - t0:.0f}s", flush=True)
    jobs, nn = [], []
    for r in q.itertuples(index=False):
        ts = smis[r.sid]
        tm = Chem.MolFromSmiles(ts)
        tk = NV.canonicalize_smiles_to_ik14(ts)
        tmass = ExactMolWt(tm)
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(tm), fps))
        sims[r.sid] = -1.0
        sims[~ok] = -1.0
        nn.append(float(sims.max()))
        idx = np.where(sims >= 0.5)[0]
        cand = []
        for j in idx[np.argsort(-sims[idx])][:40]:
            d = tmass - mass[j]
            if abs(d) < 1e-3 or abs(d) > 450 or not derive.matching_transforms(d, tol=0.004, max_steps=2):
                continue
            cand.append((smis[j], float(d), float(sims[j])))
        jobs.append((int(r.ug), tk, cand))
    print(f"candidate parent pairs {sum(len(c) for _, _, c in jobs)} in {time.time() - t0:.0f}s", flush=True)
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(3) as pool:
        res = pool.map(_check, jobs, chunksize=4)
    df = q.copy()
    df["parents"] = [n for _, n, _, _ in res]
    df["best_tan"] = [b for _, _, b, _ in res]
    df["nn_tan"] = nn
    df["rec"] = df.truth_gen.astype(bool)
    if os.environ.get("SIM1X_PARENTS_OUT"):      # label-derived: tmp/ only, never reports/
        Path(os.environ["SIM1X_PARENTS_OUT"]).write_text(json.dumps({str(u): dict(rec=bool(r), parents=f) for (u, _, _, f), r
                                                                     in zip(res, df.rec)}))
    reach = df.parents > 0
    nnq = [round(float(x), 3) for x in df.nn_tan.quantile([.1, .25, .5, .75, .9])]
    out = dict(fold=fold, regime="c3", molecules=len(df), sample_seed=2026,
               recovered=int(df.rec.sum()), reachable=int(reach.sum()),
               recovered_and_reachable=int((df.rec & reach).sum()),
               reachable_missed=int((~df.rec & reach).sum()),
               unreachable_missed=int((~df.rec & ~reach).sum()),
               recovered_but_no_parent_found=int((df.rec & ~reach).sum()),
               nn_tanimoto_q10_25_50_75_90=nnq,
               nn_tanimoto_ge=dict({f"{t}": int((df.nn_tan >= t).sum()) for t in (0.5, 0.6, 0.7, 0.8, 0.9)}),
               reachable_by_nn_bin={f"[{a},{b})": dict(n=int(((df.nn_tan >= a) & (df.nn_tan < b)).sum()),
                                                      reachable=int((reach & (df.nn_tan >= a) & (df.nn_tan < b)).sum()),
                                                      recovered=int((df.rec & (df.nn_tan >= a) & (df.nn_tan < b)).sum()))
                                   for a, b in ((0, .5), (.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01))},
               engine1_any_generated=int((df.n_gen > 0).sum()),
               missed_best_parent_tanimoto_quartiles=[round(float(x), 3) for x in
                                                      df[~df.rec & reach].best_tan.quantile([.25, .5, .75])]
               if (~df.rec & reach).any() else None,
               seconds=round(time.time() - t0))
    dest = ROOT / f"reports/val/sim1x_gen_diag_{fold}.json"
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
