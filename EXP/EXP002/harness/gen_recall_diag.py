"""expA81: why does engine 1's generator miss class-3 truths? CPU diagnosis on the 250 NPX molecules (counts only).

For every NPX truth T: search the training-library structures (all train InChIKey14s except metric-equivalents of T, as
in NPX dbdrop) for POTENTIAL PARENTS P from which casmi.derive (the generator's own rule set, <= 2 steps, tol 0.004 Da)
produces T. Prefilter: Morgan-2 Tanimoto(P, T) >= 0.5 (top 40 by Tanimoto) and a transform combination matching mass(T) - mass(P).
Then compare with what the actual NPX dbdrop run generated (truth among the generated base candidates):
  recovered            truth generated in the run
  reachable, missed    a library parent exists but the run did not generate T (parent not among the 6 analogs used,
                       below gen_min_sim, or a cap hit) -> more parents / higher caps could help
  unreachable          no library parent within 2 steps of the rule set -> needs new transforms or real de novo
No SMILES or labels are printed.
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
import production_replay as PR  # noqa: E402
from casmi import derive  # noqa: E402


def _check(job):
    import sys as _s
    _s.path.insert(0, str(ROOT / "tmp/casmi_code")); _s.path.insert(0, str(HERE))
    from casmi import derive as _d
    import npx_validation as _NV
    from rdkit import RDLogger as _RL
    _RL.DisableLog("rdApp.*")
    m, tk, cand = job
    n, best, found = 0, 0.0, []
    for psmi, d, tan in cand:
        pk = _NV.canonicalize_smiles_to_ik14(psmi)
        if pk == tk:
            continue                         # metric-equivalent of the truth: purged in dbdrop
        prods = _d.derive(psmi, d, tol=0.004, max_steps=2, max_per_analog=400)
        hit = [i for i, p in enumerate(prods) if _NV.canonicalize_smiles_to_ik14(p) == tk]
        if hit:
            n += 1
            best = max(best, tan)
            found.append((pk, round(tan, 3), hit[0]))   # parent key14, Tanimoto to truth, product index (cap test)
    return m, n, best, found


def main():
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog("rdApp.*")
    t0 = time.time()
    lab = pd.read_csv(ROOT / "reports/val/npx_contract/val_labels.csv")
    tr = pd.read_parquet(ROOT / "data/raw/train.parquet", columns=["inchikey14", "normalized_smiles"]).drop_duplicates("inchikey14")
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    smis, fps, mass = [], [], []
    for s in tr.normalized_smiles:
        m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
        if m is None:
            continue
        smis.append(s); fps.append(gen.GetFingerprint(m)); mass.append(ExactMolWt(m))
    mass = np.asarray(mass)
    print(f"train structures fingerprinted {len(smis)} in {time.time() - t0:.0f}s", flush=True)
    data = PR.load_npx_stage(ROOT / "reports/val/enveda-exp002-npx-dbdrop-full/npx/stage_cache")
    key = data["key"]
    truth_by_mid = {str(m): s for m, s in data["lab"]["smiles"].items()}
    recovered = set()
    for m, v in data["base"].items():
        t = key(truth_by_mid[str(m)])
        if any(str(f).endswith("|gen") and key(s) == t for s, f in zip(v[0], v[4])):
            recovered.add(str(m))
    jobs = []
    for m, ts in sorted(truth_by_mid.items()):
        tm = Chem.MolFromSmiles(ts)
        tk = NV.canonicalize_smiles_to_ik14(ts)
        tmass = ExactMolWt(tm)
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(tm), fps))
        idx = np.where(sims >= 0.5)[0]
        cand = []
        for j in idx[np.argsort(-sims[idx])][:40]:
            d = tmass - mass[j]
            if abs(d) < 1e-3 or abs(d) > 450 or not derive.matching_transforms(d, tol=0.004, max_steps=2):
                continue
            cand.append((smis[j], float(d), float(sims[j])))
        jobs.append((str(m), tk, cand))
    print(f"candidate parent pairs {sum(len(c) for _, _, c in jobs)} in {time.time() - t0:.0f}s", flush=True)
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(3) as pool:
        res = pool.map(_check, jobs, chunksize=4)
    rows = [dict(rec=m in recovered, parents=n, best_tan=b) for m, n, b, _ in res]
    if os.environ.get("GEN_PARENTS_OUT"):      # label-derived: tmp/ only (gitignored), never reports/
        Path(os.environ["GEN_PARENTS_OUT"]).write_text(json.dumps({m: dict(rec=m in recovered, parents=f)
                                                                   for m, _, _, f in res}))
    df = pd.DataFrame(rows)
    out = dict(molecules=len(df), recovered=int(df.rec.sum()),
               reachable=int((df.parents > 0).sum()),
               recovered_and_reachable=int((df.rec & (df.parents > 0)).sum()),
               reachable_missed=int((~df.rec & (df.parents > 0)).sum()),
               unreachable_missed=int((~df.rec & (df.parents == 0)).sum()),
               recovered_but_no_parent_found=int((df.rec & (df.parents == 0)).sum()),
               missed_best_parent_tanimoto_quartiles=[round(float(x), 3) for x in
                                                      df[~df.rec & (df.parents > 0)].best_tan.quantile([.25, .5, .75])]
               if ((~df.rec) & (df.parents > 0)).any() else None,
               seconds=round(time.time() - t0))
    dest = ROOT / "reports/val/gen_recall_diag.json"
    dest.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
