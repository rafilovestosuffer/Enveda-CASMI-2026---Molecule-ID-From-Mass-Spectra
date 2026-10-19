"""expA128c (diagnostic, decides nothing): feasibility of a mass-constrained substituent-replacement generator for the
class-3 truths engine 1's rules cannot reach (expA128 'unreachable', sim1x nplib c3, 400-sample).

1. Substituent library: every single-cut fragmentation (RDKit rdMMPA, maxCuts=1) of every training structure; the
   smaller side (<= 30 heavy atoms) with its attachment point, counted with the set of structure ids it came from.
2. For each unreachable truth T with a single-cut matched pair to one of its 3 nearest library neighbours P
   (core shared, substituent S_P in P, S_T in T): is S_T in the library from a structure other than T?
3. Candidate load: for that core, how many library substituents have mass(S) within 0.004 Da of mass(S_T)
   (= how many products a mass-matched replacement at that cut would make before scoring).
Counts only; per-truth details stay in tmp/.
    .venv/Scripts/python.exe EXP/EXP002/harness/sim1x_rgroup_feas.py
Output: reports/val/sim1x_rgroup_feas.json
"""
from __future__ import annotations

import collections
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
MAXH = 30


def frag_mass(smi, cache={}):
    if smi in cache:
        return cache[smi]
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    m = Chem.MolFromSmiles(smi.replace('[*:1]', '[H]'))
    v = ExactMolWt(m) if m is not None else None
    cache[smi] = v
    return v


def single_cuts(mol):
    """(larger side, smaller side) pairs of every single-cut fragmentation, attachment as [*:1]."""
    from rdkit.Chem import rdMMPA
    out = []
    try:
        fr = rdMMPA.FragmentMol(mol, maxCuts=1, resultsAsMols=False)
    except Exception:
        return out
    for core, chains in fr:
        parts = chains.split('.')
        if len(parts) != 2:
            continue
        a, b = parts
        out.append((a, b)); out.append((b, a))
    return out


def heavy_of(smi):
    return sum(1 for ch in smi.replace('Cl', 'X').replace('Br', 'Y') if ch.isalpha() and ch.upper() in 'CNOSPFXYI' and ch != 'H')


def main():
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    t0 = time.time()
    par = json.loads((ROOT / "tmp/sim1x_parents_nplib.json").read_text())
    q = pd.read_parquet(ROOT / "external/sim1x_oof/sim1x_oof_np_nplib.parquet", columns=["ug", "sid"])
    q = q[q.ug.astype(str).isin(par)].reset_index(drop=True)
    unreach = q[[not par[str(u)]["parents"] for u in q.ug]].reset_index(drop=True)
    st = pd.read_parquet(ROOT / "data/external/v2pool/train_structs.parquet", columns=["sid", "smiles"])
    mols = [Chem.MolFromSmiles(s) if isinstance(s, str) else None for s in st.smiles.values]
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    fps = [gen.GetFingerprint(m if m is not None else Chem.MolFromSmiles("C")) for m in mols]
    print(f"fingerprints {time.time() - t0:.0f}s", flush=True)
    # 1. substituent library (smaller side of every single cut), first two source sids per substituent (cached)
    import pickle
    cache_p = ROOT / "tmp/sim1x_rgroup_lib.pkl"
    lib = pickle.loads(cache_p.read_bytes()) if cache_p.exists() else {}
    for sid, m in enumerate(mols if not lib else []):
        if m is None or m.GetNumHeavyAtoms() > 120:
            continue
        for big, small in single_cuts(m):
            if heavy_of(small) > MAXH or heavy_of(small) > heavy_of(big):
                continue
            s = lib.get(small)
            if s is None:
                lib[small] = [sid]
            elif len(s) < 2 and s[0] != sid:
                s.append(sid)
        if sid % 25000 == 0:
            print(f"library {sid} structures, {len(lib)} substituents, {time.time() - t0:.0f}s", flush=True)
    if not cache_p.exists():
        cache_p.write_bytes(pickle.dumps(lib))
    masses = {s: frag_mass(s) for s in lib}
    keys = [s for s, v in masses.items() if v is not None]
    marr = np.asarray([masses[s] for s in keys]); order = np.argsort(marr); marr = marr[order]
    print(f"substituent library {len(lib)} ({len(keys)} with mass), {time.time() - t0:.0f}s", flush=True)
    # 2-3. per unreachable truth
    stats = collections.Counter(); loads = []; details = []
    for r in unreach.itertuples(index=False):
        tm = mols[r.sid]
        if tm is None:
            continue
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(fps[r.sid], fps)); sims[r.sid] = -1
        found = None                       # the matched pair with the LARGEST shared core over the 3 neighbours
        tc = {}
        for a, b in single_cuts(tm):
            tc.setdefault(a, b)
        for j in np.argsort(-sims)[:3]:
            pm = mols[j]
            if pm is None:
                continue
            for a, b in single_cuts(pm):
                if a in tc and tc[a] != b and (found is None or heavy_of(a) > heavy_of(found[0])):
                    found = (a, b, tc[a], int(j))
        if not found:
            stats["no_single_cut_pair"] += 1
            continue
        core, s_p, s_t, j = found
        stats["single_cut_pair"] += 1
        src = lib.get(s_t, [])
        other = [x for x in src if x != r.sid]
        stats["S_T_in_library_other_structure"] += int(bool(other))
        mt = frag_mass(s_t)
        if mt is not None:
            lo, hi = np.searchsorted(marr, mt - 0.004), np.searchsorted(marr, mt + 0.004)
            loads.append(int(hi - lo))
        details.append(dict(ug=int(r.ug), in_lib=bool(other), load=loads[-1] if mt is not None else None,
                            h_sub_t=heavy_of(s_t), nn_tan=round(float(sims[j]), 3)))
    L = np.asarray(loads) if loads else np.zeros(1)
    out = dict(unreachable=len(unreach), counts=dict(stats), substituent_library=len(lib),
               load_quantiles_q10_25_50_75_90=[int(np.quantile(L, x)) for x in (.1, .25, .5, .75, .9)],
               seconds=round(time.time() - t0))
    (ROOT / "reports/val/sim1x_rgroup_feas.json").write_text(json.dumps(out, indent=1))
    (ROOT / "tmp/sim1x_rgroup_feas_details.json").write_text(json.dumps(details))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
