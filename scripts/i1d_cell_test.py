"""Offline test of the i1 cell as built into child-141 (30 Nov 2026): decompress it from the notebook's last cell, check its
sha256, run its self-test and i1_apply on the 250 enveda-np-examples (even-hash molecules = library-confident with their true
structure at rank 1; the others = receivers with a 25-item dummy list). Checks ranks 1-2 never change and counts receivers whose
truth was inserted at rank 3 or 4. Not a pre-registered reading.
usage: python scripts/i1d_cell_test.py <notebook>
"""
import hashlib
import json
import re
import sys
import zlib
import base64

import pandas as pd
import pyarrow.parquet as pq

ROOT = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
nb = json.load(open(sys.argv[1], encoding='utf-8'))
w = ''.join(nb['cells'][-1]['source'])
blob = re.search(r"b64decode\('([^']+)'\)", w).group(1)
sha = re.search(r"hexdigest\(\) == '([0-9a-f]{64})'", w).group(1)
src = zlib.decompress(base64.b64decode(blob)).decode('utf-8')
assert hashlib.sha256(src.encode('utf-8')).hexdigest() == sha
ns = {}
exec(compile(src[:src.index("_i1_root = str(globals()")], 'i1_cell', 'exec'), ns)
print('edits', len(ns['I1_EDITS']), 'cfg', ns['I1_CFG'], 'self-test products', ns['i1_self_test']())
te = pq.read_table(f'{ROOT}/data/raw/train.parquet', filters=[('ingest_lib', '=', 'enveda-np-examples')],
                   columns=['inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']).to_pandas()
te['molecule_id'] = te.inchikey14.astype(str)
truth = te.drop_duplicates('inchikey14').set_index('inchikey14').normalized_smiles.to_dict()
conf = {m for m in truth if int(hashlib.md5(m.encode()).hexdigest(), 16) % 2 == 0}
dummy = ';'.join('C' * i + 'O' for i in range(1, 26))
sub = pd.DataFrame({'molecule_id': list(truth), 'smiles': [truth[m] + ';' + dummy.rsplit(';', 1)[0] if m in conf else dummy for m in truth]})
lib_max = {m: (1.0 if m in conf else 0.0) for m in truth}
new, stats = ns['i1_apply'](sub, te.drop(columns=['inchikey14', 'normalized_smiles']), lib_max)
print('stats', stats)
from rdkit import Chem
hit = []
for m, a, b in zip(sub.molecule_id, sub.smiles, new.smiles):
    la, lb = a.split(';'), b.split(';')
    assert la[:2] == lb[:2] and len(lb) <= 25
    if m in conf:
        continue
    ks = [Chem.MolToInchiKey(Chem.MolFromSmiles(s))[:14] if Chem.MolFromSmiles(s) else None for s in lb[2:4]]
    if m in ks:
        hit.append(m)
print('receivers', len(truth) - len(conf), 'truth inserted at rank 3-4:', len(hit), '| ranks 1-2 unchanged for all molecules')
