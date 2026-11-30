"""Quick look (30 Nov 2026, not pre-registered, no child): within-test derivative generation (WTG) upper bound on the 250
enveda-np-examples, using only their own spectra (ingest_lib == enveda-np-examples, the hidden test's campaign).

For each np-example B: candidates = every derive.py one-step product (45 transforms, all sites) of every OTHER np-example A
whose structure is known (oracle: A's truth stands for the pipeline's rank 1) and whose consensus spectrum matches B's under
the public parent-spectrum rule (greedy modified cosine, 0.02 Da, >= 4 matched peaks) at >= TAU, keeping products within
the tier's mass window of B (-3.0 / +4.6 ppm on the neutral mass). Reported per TAU: molecules with >= 1 candidate, molecules
whose truth (InChIKey-14) is a candidate, candidates per molecule, and the truth's rank when candidates are ordered by the
modified cosine of their source (ties = expected rank among equals).
Output: reports/val/within_set/wtg_oracle.json
"""
import json
import os
from collections import defaultdict

import numpy as np
import pyarrow.parquet as pq
from rdkit import Chem, RDLogger
from rdkit.Chem import AllChem, Descriptors

RDLogger.DisableLog('rdApp.*')
ROOT = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
WT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(f'{ROOT}/tmp/casmi_code/casmi/derive.py', encoding='utf-8').read().replace('from . import chem', 'chem = None')
ns = {}
exec(compile(src, 'derive.py', 'exec'), ns)
RXN = {k: AllChem.ReactionFromSmarts(v[0]) for k, v in ns['_TRANSFORMS'].items()}
import importlib.util
spec = importlib.util.spec_from_file_location('vtc', f'{WT}/tmp/psport/ps512/vt_core.py')
vtc = importlib.util.module_from_spec(spec); spec.loader.exec_module(vtc)

t = pq.read_table(f'{ROOT}/data/raw/train.parquet', filters=[('ingest_lib', '=', 'enveda-np-examples')],
                  columns=['inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities', 'instrument_type']).to_pandas()
print('rows', len(t), 'instruments', t.instrument_type.value_counts().to_dict(), 'adducts', t.adduct.value_counts().head(5).to_dict(), flush=True)
st = t.drop_duplicates('inchikey14').set_index('inchikey14').normalized_smiles.to_dict()
cons = {}
for (k, ad), g in t[t.adduct.isin(vtc.PS_ADD)].groupby(['inchikey14', 'adduct']):
    c = vtc.ps_consensus([(float(r.precursor_mz), r.ms2_mzs, r.ms2_normalized_intensities) for r in g.head(6).itertuples()])
    if c is not None:
        cons[(k, ad)] = c
mass = {k: Descriptors.ExactMolWt(Chem.MolFromSmiles(s)) for k, s in st.items()}


def prods(smi):
    m = Chem.MolFromSmiles(smi); out = {}
    for name, rx in RXN.items():
        try:
            ps = rx.RunReactants((m,), maxProducts=200)
        except Exception:
            continue
        for tup in ps:
            p = tup[0]
            try:
                Chem.SanitizeMol(p); k = Chem.MolToInchiKey(p)[:14]
            except Exception:
                continue
            if k and k not in out:
                out[k] = Descriptors.ExactMolWt(p)
    return out


P = {k: prods(s) for k, s in st.items()}
keys = sorted(st)
S = {}
for b in keys:
    for a in keys:
        if a == b:
            continue
        best = 0.0
        for ad in vtc.PS_ADD:
            if (a, ad) in cons and (b, ad) in cons:
                sc, n = vtc.ps_modcos(cons[(b, ad)], cons[(a, ad)])
                if n >= 4 and sc > best:
                    best = sc
        S[(b, a)] = best
res = []
for tau in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5):
    ncand, hit, ranks, nany = [], 0, [], 0
    for b in keys:
        mb = mass[b]; cand = {}
        for a in keys:
            if a == b or S[(b, a)] < tau or (tau == 0.0 and S[(b, a)] <= 0):
                continue
            for pk, pm in P[a].items():
                ppm = (mb - pm) / pm * 1e6
                if -3.0 <= ppm <= 4.6 and pk != a:
                    cand[pk] = max(cand.get(pk, 0.0), S[(b, a)])
        if cand:
            nany += 1
        ncand.append(len(cand))
        if b in cand:
            hit += 1
            sb = cand[b]; higher = sum(1 for v in cand.values() if v > sb); ties = sum(1 for v in cand.values() if v == sb)
            ranks.append(higher + (ties + 1) / 2)
    r = dict(tau=tau, molecules=len(keys), with_candidates=nany, truth_in_candidates=hit,
             cand_median=float(np.median([x for x in ncand if x] or [0])), cand_mean=float(np.mean(ncand)),
             truth_rank_median=float(np.median(ranks)) if ranks else None, truth_rank1_share=float(np.mean(np.array(ranks) <= 1.0)) if ranks else None,
             mrr_if_listed=float(np.sum([1 / x for x in ranks]) / len(keys)) if ranks else 0.0)
    print(json.dumps(r), flush=True); res.append(r)
os.makedirs(f'{WT}/reports/val/within_set', exist_ok=True)
json.dump(res, open(f'{WT}/reports/val/within_set/wtg_oracle.json', 'w'), indent=1)
