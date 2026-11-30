"""Tier reach of the enveda-np-examples (30 Nov 2026; quick look, not pre-registered).

The 250 np-examples come from the hidden test's timsTOF campaign. For each, is its structure one derive.py transform (45 of the
tier's transforms) from ANOTHER pool structure, i.e. would the virtual tier hold it if it were a hidden molecule? Uses the
positives of our stage-A run (`E:/runs/enveda-vtlp/vtlp-pos-*`: every (pool parent, transform, product) whose product is a pool
structure; hashes = blake2b-8 of RDKit 2026.03.3 canonical SMILES, same RDKit here). Split by parent: another np-example only
(within-set, i1 territory) vs any other pool structure (what the tier reaches for a hidden molecule).
Output: reports/val/within_set/np_tier_reach.json
"""
import glob
import hashlib
import json
from collections import Counter

import numpy as np
import pyarrow.parquet as pq
from rdkit import Chem, RDLogger

RDLogger.DisableLog('rdApp.*')
ROOT = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
E = 'E:/runs/enveda-vtlp'


def h64(s):
    return int.from_bytes(hashlib.blake2b(s.encode('utf-8'), digest_size=8).digest(), 'little')


te = pq.read_table(f'{ROOT}/data/raw/train.parquet', filters=[('ingest_lib', '=', 'enveda-np-examples')],
                   columns=['inchikey14', 'normalized_smiles']).to_pandas().drop_duplicates('inchikey14')
pool_h = np.load(f'{E}/_dataset_pos/pool_h.npy')
row_of = {}
for i, h in enumerate(pool_h):
    if h:
        row_of.setdefault(int(h), i)
np_rows, np_h = {}, {}
for k, s in zip(te.inchikey14, te.normalized_smiles):
    m = Chem.MolFromSmiles(s)
    if m is None:
        continue
    h = h64(Chem.MolToSmiles(m))
    np_h[k] = h
    if h in row_of:
        np_rows[k] = row_of[h]
print('np-examples', len(te), 'parsed', len(np_h), 'found in pool', len(np_rows))
np_row_set = set(np_rows.values())
want = {h: k for k, h in np_h.items()}
par_of = {k: [] for k in np_h}
tf_names = None
for f in sorted(glob.glob(f'{E}/vtlp-pos-*/outputs/pos*.npz')):
    z = np.load(f)
    tfj = sorted(glob.glob(f.replace('pos', 'tf').replace('.npz', '.json').replace('/tf', '/tf', 1)))
    sel = np.isin(z['prod_h'], np.array(list(want), dtype=np.uint64))
    for p, t, hh in zip(z['par'][sel], z['tf'][sel], z['prod_h'][sel]):
        par_of[want[int(hh)]].append((int(p), int(t)))
names = None
tj = sorted(glob.glob(f'{E}/vtlp-pos-*/outputs/tf*.json'))
if tj:
    names = json.load(open(tj[0]))
res = Counter()
tf_count = Counter()
for k, lst in par_of.items():
    own = np_rows.get(k, -1)
    lst = [(p, t) for p, t in lst if p != own]
    other = [(p, t) for p, t in lst if p not in np_row_set]
    within = [(p, t) for p, t in lst if p in np_row_set]
    res['any_parent'] += bool(lst)
    res['non_np_parent'] += bool(other)
    res['np_parent_only'] += bool(within) and not other
    for p, t in other[:1]:
        tf_count[t] += 1
out = {'np_examples': len(te), 'in_pool': len(np_rows), **res,
       'top_transforms_non_np': [(names[t] if isinstance(names, list) and t < len(names) else t, n) for t, n in tf_count.most_common(12)]}
print(json.dumps(out, indent=1))
json.dump(out, open('reports/val/within_set/np_tier_reach.json', 'w'), indent=1)
