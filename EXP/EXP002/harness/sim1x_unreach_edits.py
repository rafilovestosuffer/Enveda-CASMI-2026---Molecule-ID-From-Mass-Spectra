"""expA128b (diagnostic, decides nothing): for the sim1x nplib class-3 truths that engine 1's rule set cannot build from
any library parent (expA128 'unreachable'), what edit separates the truth T from its nearest library structures P?

For each such T: the 3 most Tanimoto-similar library structures (Morgan-2, all training structures except T). For each
(P, T): matched-molecular-pair analysis with RDKit rdMMPA (single cut, then double cut): a shared core with different
substituents -> the transform 'chain_P >> chain_T' (attachment points as [*]). Counts only: how many unreachable truths
have a single-cut / double-cut MMP to one of their 3 neighbours, the mass gaps, and the most frequent transforms (as
canonical chain-pair SMILES; these are generic fragments, not identifiers). Reachable truths are analysed the same way
as a reference.
    .venv/Scripts/python.exe EXP/EXP002/harness/sim1x_unreach_edits.py
Output: reports/val/sim1x_unreach_edits.json
"""
from __future__ import annotations

import collections
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]


def mmp_pairs(ma, mb, cuts):
    from rdkit.Chem import rdMMPA
    from rdkit import Chem
    fa = rdMMPA.FragmentMol(ma, maxCuts=cuts, resultsAsMols=False)
    fb = rdMMPA.FragmentMol(mb, maxCuts=cuts, resultsAsMols=False)
    ia = {}
    for core, chains in fa:
        key = core if cuts > 1 else chains.split('.')[0] if core == '' else core
        if cuts == 1:            # single cut: FragmentMol returns ('', 'A.B'); either piece can be the core
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            for c, s in ((parts[0], parts[1]), (parts[1], parts[0])):
                ia.setdefault(c, set()).add(s)
        else:
            ia.setdefault(core, set()).add(chains)
    out = []
    for core, chains in fb:
        if cuts == 1:
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            cands = ((parts[0], parts[1]), (parts[1], parts[0]))
        else:
            cands = ((core, chains),)
        for c, s in cands:
            if c in ia:
                for sa in ia[c]:
                    if sa != s:
                        out.append((c, sa, s))
    return out


def heavy(smi):
    from rdkit import Chem
    m = Chem.MolFromSmiles(smi)
    return m.GetNumHeavyAtoms() if m is not None else 99


def main():
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    t0 = time.time()
    par = json.loads((ROOT / "tmp/sim1x_parents_nplib.json").read_text())
    q = pd.read_parquet(ROOT / "external/sim1x_oof/sim1x_oof_np_nplib.parquet", columns=["ug", "sid", "truth_gen"])
    q = q[q.ug.astype(str).isin(par)].reset_index(drop=True)
    st = pd.read_parquet(ROOT / "data/external/v2pool/train_structs.parquet", columns=["sid", "smiles", "mass"])
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    mols = [Chem.MolFromSmiles(s) if isinstance(s, str) else None for s in st.smiles.values]
    fps = [gen.GetFingerprint(m if m is not None else Chem.MolFromSmiles("C")) for m in mols]
    print(f"fingerprints {time.time() - t0:.0f}s", flush=True)
    res = {"unreachable": collections.Counter(), "reachable": collections.Counter()}
    trans = {"unreachable": collections.Counter(), "reachable": collections.Counter()}
    gaps = {"unreachable": [], "reachable": []}
    for r in q.itertuples(index=False):
        grp = "reachable" if par[str(r.ug)]["parents"] else "unreachable"
        tm = mols[r.sid]
        if tm is None:
            continue
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(fps[r.sid], fps)); sims[r.sid] = -1
        nb = np.argsort(-sims)[:3]
        kind = "none"
        for j in nb:
            pm = mols[j]
            if pm is None:
                continue
            p1 = mmp_pairs(pm, tm, 1)
            if p1:
                kind = "single_cut" if kind != "single_cut" else kind
                c, a, b = min(p1, key=lambda x: heavy(x[1]) + heavy(x[2]))
                trans[grp][f"{a}>>{b}"] += 1
                gaps[grp].append(round(float(st.mass.values[r.sid] - st.mass.values[j]), 3))
                break
            p2 = mmp_pairs(pm, tm, 2)
            if p2 and kind == "none":
                kind = "double_cut"
        res[grp][kind] += 1
        res[grp]["nn_tan_ge_0.7"] += int(sims[nb[0]] >= 0.7)
    out = dict(groups={g: dict(c) for g, c in res.items()},
               top_transforms={g: trans[g].most_common(40) for g in trans},
               distinct_transforms={g: len(trans[g]) for g in trans},
               gap_quartiles={g: [float(np.quantile(v, x)) for x in (.1, .25, .5, .75, .9)] if v else None for g, v in gaps.items()},
               seconds=round(time.time() - t0))
    (ROOT / "reports/val/sim1x_unreach_edits.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "top_transforms"}, indent=1))
    for g in ("unreachable", "reachable"):
        print(g, "top transforms:", out["top_transforms"][g][:15])


if __name__ == "__main__":
    main()
