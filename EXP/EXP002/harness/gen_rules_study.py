"""expA111: would a fixed set of new / widened derivation rules build the NPX truths that engine 1's rule generator cannot
reach? CPU, aggregates only (no SMILES, no per-molecule output).

    .venv/Scripts/python.exe EXP/EXP002/harness/gen_rules_study.py

PRE-REGISTERED 17 Oct 2026 ~17:25 UTC, before any number of this study. Motivation (expA87, gen_unreach_diag.py): of the
57 NPX truths that no <= 2-step derivation of a library structure builds, 26 have a mass gap that a <= 2-step combination
of the EXISTING rules explains while the rules' SMARTS do not fit the site, and 8 need new transforms. Reading the rule
table (casmi/derive.py _TRANSFORMS) shows asymmetric coverage: glycosylation / methylation exclude carboxyl OH (no ester
glycosides, no methyl esters), several additions have no removal twin (C-glycoside, glucuronyl, coumaroyl, feruloyl,
caffeoyl, galloyl, benzoyl, O-prenyl), and N-glycosides, methylenedioxy bridges, epoxides, aliphatic C-methyl and vinylic
hydroxyls are absent. NEW below is fixed now; each rule is unit-checked on toy molecules for its formula delta.
Targets / parents: exactly expA87's: truths with no truth-producing parent and not generated (tmp/gen_parents_npx.json),
parents = up to 10 nearest training structures (Morgan-2 Tanimoto >= 0.5, metric-equivalents of the truth excluded).
A target is COVERED by a new rule r if r alone, or r combined with one existing rule (either order), applied to one of its
parents builds the truth (official metric key). Inflation of r = mean number of distinct products per structure on 500
random training structures (seed 0, label-free), relative to the existing rule set's single-step products.
RULE (whether a CPU base-list recall kernel is worth building): a subset of NEW covering >= 8 of the 57 targets with total
inflation <= +30% of the existing single-step products. Even then the generator change must pass the expA84-style CPU
recall gate and the do-no-harm panel clauses before any child.
Output: reports/val/gen_rules_study.json
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tmp/casmi_code"))
import npx_validation as NV  # noqa: E402
from casmi import derive  # noqa: E402

NEW = {
    "hexose_ester": ("[O;H1;$(OC=O):1]>>[O:1]C1OC(CO)C(O)C(O)C1O", dict(C=6, H=10, O=5)),
    "pentose_ester": ("[O;H1;$(OC=O):1]>>[O:1]C1OCC(O)C(O)C1O", dict(C=5, H=8, O=4)),
    "deoxyhexose_ester": ("[O;H1;$(OC=O):1]>>[O:1]C1OC(C)C(O)C(O)C1O", dict(C=6, H=10, O=4)),
    "glucuronyl_ester": ("[O;H1;$(OC=O):1]>>[O:1]C1OC(C(=O)O)C(O)C(O)C1O", dict(C=6, H=8, O=6)),
    "methyl_ester": ("[O;H1;$(OC=O):1]>>[O:1]C", dict(C=1, H=2)),
    "hexose_N": ("[N;H1,H2;!$(NC=O):1]>>[N:1]C1OC(CO)C(O)C(O)C1O", dict(C=6, H=10, O=5)),
    "dehexose_C": ("[c:1]C1OC(CO)C(O)C(O)C1O>>[c:1]", dict(C=-6, H=-10, O=-5)),
    "deglucuronyl": ("[O:1]C1OC(C(=O)O)C(O)C(O)C1O>>[O:1]", dict(C=-6, H=-8, O=-6)),
    "decoumaroyl": ("[O:1]C(=O)C=Cc1ccc(O)cc1>>[O:1]", dict(C=-9, H=-6, O=-2)),
    "deferuloyl": ("[O:1]C(=O)C=Cc1ccc(O)c(OC)c1>>[O:1]", dict(C=-10, H=-8, O=-3)),
    "decaffeoyl": ("[O:1]C(=O)C=Cc1ccc(O)c(O)c1>>[O:1]", dict(C=-9, H=-6, O=-3)),
    "degalloyl": ("[O:1]C(=O)c1cc(O)c(O)c(O)c1>>[O:1]", dict(C=-7, H=-4, O=-4)),
    "debenzoyl": ("[O:1]C(=O)c1ccccc1>>[O:1]", dict(C=-7, H=-4, O=-1)),
    "deprenyl_O": ("[O:1]CC=C(C)C>>[O:1]", dict(C=-5, H=-8)),
    "methylenedioxy": ("[c:1]([OH:3]):[c:2][OH:4]>>[c:1]1:[c:2][O:4]C[O:3]1", dict(C=1)),
    "epoxide": ("[C:1]=[C:2]>>[C:1]1O[C:2]1", dict(O=1)),
    "methyl_C": ("[C;H2,H3;!$(C=O):1]>>[C:1]C", dict(C=1, H=2)),
    "hydroxyl_vinyl": ("[C;H1;$(C=C):1]>>[C:1]O", dict(O=1)),
}
TOY = {  # label-free unit checks: (rule, toy SMILES that must give >= 1 product)
    "hexose_ester": "OC(=O)c1ccccc1", "pentose_ester": "OC(=O)CCC", "deoxyhexose_ester": "OC(=O)CCC",
    "glucuronyl_ester": "OC(=O)CCC", "methyl_ester": "OC(=O)c1ccccc1", "hexose_N": "NCc1ccccc1",
    "dehexose_C": "OC1C(O)C(O)C(CO)OC1c1ccccc1", "deglucuronyl": "O=C(O)C1OC(Oc2ccccc2)C(O)C(O)C1O",
    "decoumaroyl": "O=C(C=Cc1ccc(O)cc1)OCC", "deferuloyl": "COc1cc(C=CC(=O)OCC)ccc1O",
    "decaffeoyl": "O=C(C=Cc1ccc(O)c(O)c1)OCC", "degalloyl": "O=C(OCC)c1cc(O)c(O)c(O)c1", "debenzoyl": "O=C(OCC)c1ccccc1",
    "deprenyl_O": "CC(C)=CCOc1ccccc1", "methylenedioxy": "Oc1ccccc1O", "epoxide": "C=CCC", "methyl_C": "CCO",
    "hydroxyl_vinyl": "CC=CC",
}


def _formula_delta_ok(name, smi):
    from rdkit import Chem
    from rdkit.Chem import AllChem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    from collections import Counter as C
    import re
    def counts(m):
        f = CalcMolFormula(m)
        out = C()
        for el, n in re.findall(r"([A-Z][a-z]?)(\d*)", f):
            out[el] += int(n) if n else 1
        return out
    rxn = AllChem.ReactionFromSmarts(NEW[name][0])
    m = Chem.MolFromSmiles(smi)
    prods = []
    for ps in rxn.RunReactants((m,)):
        p = ps[0]
        try:
            Chem.SanitizeMol(p)
            prods.append(p)
        except Exception:
            continue
    if not prods:
        return False
    a, b = counts(m), counts(prods[0])
    delta = {el: b[el] - a[el] for el in set(a) | set(b) if b[el] - a[el]}
    return delta == {k: v for k, v in NEW[name][1].items() if v}


def products(mol, rules):
    """{metric key: smiles} of single-step products of mol under rules {name: (smarts, delta)}."""
    from rdkit import Chem
    from rdkit.Chem import AllChem
    out = {}
    for name, (sma, _) in rules.items():
        rxn = AllChem.ReactionFromSmarts(sma)
        try:
            res = rxn.RunReactants((mol,))
        except Exception:
            continue
        for ps in res[:64]:
            p = ps[0]
            try:
                Chem.SanitizeMol(p)
                s = Chem.MolToSmiles(p)
            except Exception:
                continue
            out.setdefault(s, name)
    return out


def main():
    from rdkit import Chem, DataStructs, RDLogger
    from rdkit.Chem import rdFingerprintGenerator
    RDLogger.DisableLog("rdApp.*")
    bad = [n for n, s in TOY.items() if not _formula_delta_ok(n, s)]
    assert not bad, f"rules failing their formula unit check: {bad}"
    old = {n: v for n, v in derive._TRANSFORMS.items()}
    par = json.loads((ROOT / "tmp/gen_parents_npx.json").read_text(encoding="utf-8"))
    lab = pd.read_csv(ROOT / "reports/val/npx_contract/val_labels.csv", dtype={"molecule_id": str}).set_index("molecule_id")
    tr = pd.read_parquet(ROOT / "data/raw/train.parquet", columns=["inchikey14", "normalized_smiles"]).drop_duplicates("inchikey14")
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
    smis, fps = [], []
    for s in tr.normalized_smiles:
        m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
        if m is None:
            continue
        smis.append(s); fps.append(gen.GetFingerprint(m))
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    def ik(m):
        try:
            return Chem.MolToInchiKey(m)[:14]
        except Exception:
            return None
    def hits(mol_products, tf, tk):
        """rules whose product has the truth's formula and InChIKey14 (formula pre-filter keeps this fast)"""
        out = set()
        for s_, r_ in mol_products.items():
            m_ = Chem.MolFromSmiles(s_)
            if m_ is not None and CalcMolFormula(m_) == tf and ik(m_) == tk:
                out.add(r_)
        return out
    targets = [m for m, p in par.items() if not p["parents"] and not p["rec"]]
    cover, per_target, sanity_old = Counter(), [], 0
    for mid in targets:
        ts = lab.loc[mid, "smiles"]
        tm = Chem.MolFromSmiles(ts)
        tk_metric = NV.canonicalize_smiles_to_ik14(ts)
        tk, tf = ik(tm), CalcMolFormula(tm)
        sims = np.asarray(DataStructs.BulkTanimotoSimilarity(gen.GetFingerprint(tm), fps))
        idx = [j for j in np.argsort(-sims)[:10] if sims[j] >= 0.5 and NV.canonicalize_smiles_to_ik14(smis[j]) != tk_metric]
        hit_rules = set()
        for j in idx:
            pm = Chem.MolFromSmiles(smis[j])
            p_new, p_old = products(pm, NEW), products(pm, old)
            if hits(p_old, tf, tk):
                sanity_old += 1
            hit_rules |= hits(p_new, tf, tk)
            if not hit_rules:                       # existing rule then new rule
                for s1 in list(p_old)[:64]:
                    m1 = Chem.MolFromSmiles(s1)
                    if m1 is not None:
                        hit_rules |= hits(products(m1, NEW), tf, tk)
            if not hit_rules:                       # new rule then existing rule
                for s1, r1 in list(p_new.items())[:64]:
                    m1 = Chem.MolFromSmiles(s1)
                    if m1 is not None and hits(products(m1, old), tf, tk):
                        hit_rules.add(r1)
            if hit_rules:
                break
        for r in hit_rules:
            cover[r] += 1
        per_target.append(hit_rules)
    any_cover = sum(1 for h in per_target if h)
    rng = np.random.default_rng(0)
    sample = [smis[i] for i in rng.choice(len(smis), size=500, replace=False)]
    n_old, n_new = Counter(), Counter()
    tot_old = tot_new = 0
    for s in sample:
        m = Chem.MolFromSmiles(s)
        po, pn = products(m, old), products(m, NEW)
        tot_old += len(po); tot_new += len(pn)
        for _, r in pn.items():
            n_new[r] += 1
    infl = {r: round(n_new[r] / max(tot_old, 1), 4) for r in NEW}
    best = sorted(cover, key=lambda r: (-cover[r], infl[r]))
    chosen, cov_set_infl = [], 0.0
    for r in best:
        if cov_set_infl + infl[r] <= 0.30:
            chosen.append(r); cov_set_infl += infl[r]
    res = dict(rule="expA111 pre-registered 17 Oct 2026 ~17:25 UTC (docstring)", targets=len(targets),
               covered_by_any_new_rule=any_cover, covered_per_rule=dict(cover), inflation_vs_existing_single_step=infl,
               existing_single_step_products_per_structure=round(tot_old / len(sample), 2),
               sanity_existing_rules_build_truth_from_nearest_parents=sanity_old,
               greedy_subset_within_30pct=chosen, greedy_subset_inflation=round(cov_set_infl, 4))
    res["subset_distinct_targets_covered"] = sum(1 for h in per_target if h & set(chosen))
    res["match_key"] = "formula + standard InChIKey14 (proxy for the official tautomer key)"
    res["gate_worth_cpu_kernel"] = bool(res["subset_distinct_targets_covered"] >= 8)
    (ROOT / "reports/val/gen_rules_study.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
