"""expA134 (diagnostic, decides nothing): isomer moves on engine 1's own top POOL candidates as class-3 parents.

For each sim1x nplib c3 query of the expA128 sample (400, seed 2026; truth removed from the pool, so engine 1's pool
candidates are same-mass structures that are NOT the truth): take the top-K non-generated candidates of engine 1's own
out-of-fold list (keys50 -> pool SMILES), and apply
  ISO-R  casmi.derive with delta = target - mass(P) (~0, so remove+add pairs of engine 1's rules: substituent moves)
  ISO-S  substituent swap at delta ~0 (smaller side of each single cut replaced by a library substituent of the same
         capped mass; swaplib.parquet, substituents whose only source is the truth dropped)
and check whether the truth (InChIKey14, RDKit standard InChI) is among the products. Counts only.
    .venv/Scripts/python.exe EXP/EXP002/harness/sim1x_iso_diag.py
Output: reports/val/sim1x_iso_diag.json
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
K = int(os.environ.get("ISO_K", "5"))
_LIB = {}


def _init():
    sl = pd.read_parquet(ROOT / "reports/val/swaplib/dfp_out/swaplib.parquet")
    _LIB.update(M=sl["mass"].values, S=sl["sub"].values, N=sl["n_src"].values, K=[list(x) for x in sl["src_keys"].values])


def _job(args):
    import sys as _s
    _s.path.insert(0, str(ROOT / "tmp/casmi_code")); _s.path.insert(0, str(HERE))
    from casmi import derive as _d
    import npx_validation as _NV
    from rdkit import Chem, RDLogger
    from rdkit.Chem import rdMMPA
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog("rdApp.*")
    ug, tk, tkey_pool, target, parents = args
    LIBM, LIBS, LIBN, LIBK = _LIB['M'], _LIB['S'], _LIB['N'], _LIB['K']
    MH = 1.00782503207
    tol = max(0.004, target * 10e-6)

    def ik(s):
        m = Chem.MolFromSmiles(s)
        try:
            return Chem.MolToInchiKey(m)[:14] if m is not None else ''
        except Exception:
            return ''

    def heavy(s):
        s = s.replace('Cl', 'X').replace('Br', 'Y')
        return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')

    def cmass(f):
        m = Chem.MolFromSmiles(f.replace('[*:1]', '[H]'))
        return ExactMolWt(m) if m is not None else np.nan

    hit_r = hit_s = False
    n_r = n_s = 0
    for psmi, pmass in parents:
        try:
            prods = _d.derive(psmi, target - pmass, tol=tol, max_steps=2, max_per_analog=300)
        except Exception:
            prods = []
        n_r += len(prods)
        if not hit_r and any(ik(p) == tk for p in prods):
            hit_r = True
        pm = Chem.MolFromSmiles(psmi)
        if pm is None:
            continue
        try:
            frs = rdMMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
        except Exception:
            continue
        for _c, chains in frs:
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            a, b = parts
            big, small = (a, b) if heavy(a) >= heavy(b) else (b, a)
            if heavy(small) > 30:
                continue
            mb = cmass(big)
            if not np.isfinite(mb):
                continue
            need = target - mb + 2 * MH
            lo, hi = np.searchsorted(LIBM, need - tol), np.searchsorted(LIBM, need + tol)
            bm = Chem.MolFromSmiles(big)
            if bm is None:
                continue
            for j in range(lo, min(hi, lo + 40)):
                s2 = LIBS[j]
                if s2 == small:
                    continue
                ks = LIBK[j]
                if LIBN[j] <= len(ks) and all(k == tkey_pool for k in ks):
                    continue
                sm = Chem.MolFromSmiles(s2)
                if sm is None:
                    continue
                try:
                    pz = Chem.molzip(bm, sm); Chem.SanitizeMol(pz); ps = Chem.MolToSmiles(pz)
                except Exception:
                    continue
                n_s += 1
                if not hit_s and ik(ps) == tk:
                    hit_s = True
    return ug, hit_r, hit_s, n_r, n_s


def main():
    import npx_validation as NV
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    t0 = time.time()
    q = pd.read_parquet(ROOT / "external/sim1x_oof/sim1x_oof_np_nplib.parquet",
                        columns=["ug", "sid", "fold", "regime", "truth_gen", "keys50", "target"])
    q = q[(q.fold == "nplib") & (q.regime == "c3")].reset_index(drop=True)
    rng = np.random.default_rng(2026)
    q = q.iloc[np.sort(rng.choice(len(q), size=min(400, len(q)), replace=False))].reset_index(drop=True)
    st = pd.read_parquet(ROOT / "data/external/v2pool/train_structs.parquet", columns=["sid", "smiles", "key"])
    pm = pd.read_parquet(ROOT / "data/external/v2pool/pool_meta.parquet", columns=["key", "smiles", "mass"])
    k2 = dict(zip(pm.key.values, zip(pm.smiles.values, pm.mass.values)))
    jobs = []
    for r in q.itertuples(index=False):
        tsmi = st.smiles.values[r.sid]; tkey = st.key.values[r.sid]
        _tm = Chem.MolFromSmiles(tsmi); tk = Chem.MolToInchiKey(_tm)[:14] if _tm is not None else ''
        par = []
        for k in r.keys50:
            if k == tkey or k not in k2:
                continue                       # generated candidates and the (removed) truth are not pool parents
            par.append(k2[k])
            if len(par) >= K:
                break
        jobs.append((int(r.ug), tk, tkey, float(r.target), par))
    print(f"jobs {len(jobs)} prepared in {time.time() - t0:.0f}s", flush=True)
    import multiprocessing as mp
    with mp.get_context("spawn").Pool(3, initializer=_init) as pool:
        res = pool.map(_job, jobs, chunksize=4)
    df = pd.DataFrame(res, columns=["ug", "iso_r", "iso_s", "n_r", "n_s"]).merge(q[["ug", "truth_gen"]], on="ug")
    out = dict(queries=len(df), K=K, engine1_generated=int(df.truth_gen.sum()), iso_rules=int(df.iso_r.sum()),
               iso_swap=int(df.iso_s.sum()), iso_any=int((df.iso_r | df.iso_s).sum()),
               new_vs_engine1=int(((df.iso_r | df.iso_s) & (df.truth_gen == 0)).sum()),
               products_rules_mean=round(float(df.n_r.mean()), 1), products_swap_mean=round(float(df.n_s.mean()), 1),
               seconds=round(time.time() - t0))
    (ROOT / "reports/val/sim1x_iso_diag.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
