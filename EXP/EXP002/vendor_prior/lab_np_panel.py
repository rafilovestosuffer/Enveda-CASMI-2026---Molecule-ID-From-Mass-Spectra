"""expA217 dev lab (diagnostic, not a gate): vendor-catalogue rank-1 promotion on the 250 NP-example panel lists.

Rule P(K, C): if the list's rank 1 is not in catalogue C and one of ranks 2..K is, the best-ranked such candidate moves to
rank 1 (others keep their order). Keys are RDKit InChIKey-14 (catalogue membership key); truths = train inchikey14.
Caveat: the NP examples are 'deliberately common' standards and 42 % of them are AnalytiCon MEGx, so this panel's
catalogue base rate is not the hidden test's. Reported: MRR delta, rank-1 gains/losses, fires, paired bootstrap.

Usage: .venv python lab_np_panel.py <collections_k14.parquet> <out.json>
"""
import sys, json
import numpy as np, pandas as pd
import pyarrow.dataset as ds
from rdkit import Chem, RDLogger
RDLogger.DisableLog('rdApp.*')
R = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
sys.path.insert(0, R); sys.path.insert(0, R + '/EXP/EXP002/harness')

coll = pd.read_parquet(sys.argv[1])
CATS = {
    'megx': set(coll[coll.collection == 'AnalytiCon Discovery NPs'].key14),
    'phytolab': set(coll[coll.collection.str.startswith('PhytoLab')].key14),
    'specs': set(coll[coll.collection == 'Specs Natural Products'].key14),
}
CATS['megx_or_phytolab'] = CATS['megx'] | CATS['phytolab']

# molecule ids exactly as the NPX harness (sorted tautomer metric keys) -> map id -> truth inchikey14
from npx_validation import taut_key_nostrip
q = ds.dataset(R + '/data/raw/train.parquet').to_table(columns=['normalized_smiles', 'inchikey14'],
        filter=ds.field('ingest_lib') == 'enveda-np-examples').to_pandas().drop_duplicates('normalized_smiles')
q['mk'] = q.normalized_smiles.map(taut_key_nostrip)
mp = {k: f'npx_{i:04d}' for i, k in enumerate(sorted(q.mk.unique()))}
q['mid'] = q.mk.map(mp)
truth = q.drop_duplicates('mid').set_index('mid').inchikey14.to_dict()
assert len(truth) == 250

_k = {}
def k14(s):
    if s not in _k:
        m = Chem.MolFromSmiles(s)
        _k[s] = Chem.MolToInchiKey(m)[:14] if m is not None else None
    return _k[s]

def rr(keys, t):
    return 1.0 / (keys.index(t) + 1) if t in keys[:25] else 0.0

def boot(x, B=10000, seed=0):
    rng = np.random.default_rng(seed); m = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return [float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]

out = {}
for panel in ['enveda-exp002-npx-lib-full', 'enveda-exp002-npx-dbdrop-full']:
    sub = pd.read_csv(f'{R}/reports/val/{panel}/submission.csv').set_index('molecule_id').smiles
    lists = {m: [k14(s) for s in str(sub[m]).split(';') if s][:25] for m in truth}
    base = np.array([rr(lists[m], truth[m]) for m in truth])
    res = dict(base_mrr=float(base.mean()), base_top1=int((base == 1).sum()),
               truth_in_list=int(sum(truth[m] in lists[m] for m in truth)))
    for cn, C in CATS.items():
        res[f'truth_in_{cn}'] = int(sum(truth[m] in C for m in truth))
        for K in [2, 3, 5, 10, 25]:
            new, fires, fire_ok = [], 0, 0
            for m in truth:
                L = lists[m]
                if L and L[0] not in C:
                    j = next((i for i in range(1, min(K, len(L))) if L[i] in C), None)
                    if j is not None:
                        L = [L[j]] + L[:j] + L[j + 1:]
                        fires += 1; fire_ok += int(L[0] == truth[m])
                new.append(rr(L, truth[m]))
            new = np.array(new); d = new - base
            res[f'{cn}_K{K}'] = dict(delta=boot(d), fires=fires, fire_truth=fire_ok,
                                     g1=int(((new == 1) & (base < 1)).sum()), l1=int(((base == 1) & (new < 1)).sum()))
    out[panel] = res
    print(panel, json.dumps(res, indent=1))
json.dump(out, open(sys.argv[2], 'w'), indent=1)
