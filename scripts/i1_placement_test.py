"""Offline test of a built i1 placement variant (30 Nov 2026, D-2026-11-30-08): decompress the cell from the notebook's last cell,
check its sha256, run i1_apply on the 250 enveda-np-examples (even-hash molecules = library-confident with their TRUE structure at
rank 1 = oracle parents; the others = receivers whose list is 25 dummy structures, so every insert is new). Checks that ranks above
the insert rank never change and that at most max_per_molecule structures are inserted, and reports the precision of the inserts:
receivers with an insert, and how many have the truth as the FIRST insert / among the inserts. Not a pre-registered reading.
usage: python scripts/i1_placement_test.py <notebook> [<notebook> ...]
"""
import base64
import hashlib
import json
import re
import sys
import zlib

import pandas as pd
import pyarrow.parquet as pq
from rdkit import Chem, RDLogger

RDLogger.DisableLog('rdApp.*')
ROOT = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
te = pq.read_table(f'{ROOT}/data/raw/train.parquet', filters=[('ingest_lib', '=', 'enveda-np-examples')],
                   columns=['inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']).to_pandas()
te['molecule_id'] = te.inchikey14.astype(str)
truth = te.drop_duplicates('inchikey14').set_index('inchikey14').normalized_smiles.to_dict()
conf = {m for m in truth if int(hashlib.md5(m.encode()).hexdigest(), 16) % 2 == 0}
dummy = [('C' * i) + 'O' for i in range(1, 26)]
sub = pd.DataFrame({'molecule_id': list(truth),
                    'smiles': [';'.join([truth[m]] + dummy[:24]) if m in conf else ';'.join(dummy) for m in truth]})
lib_max = {m: (1.0 if m in conf else 0.0) for m in truth}
k14 = {}


def key(s):
    if s not in k14:
        mol = Chem.MolFromSmiles(s)
        k14[s] = Chem.MolToInchiKey(mol)[:14] if mol is not None else None
    return k14[s]


for path in sys.argv[1:]:
    nb = json.load(open(path, encoding='utf-8'))
    w = ''.join(nb['cells'][-1]['source'])
    blob = re.search(r"b64decode\('([^']+)'\)", w).group(1)
    sha = re.search(r"hexdigest\(\) == '([0-9a-f]{64})'", w).group(1)
    src = zlib.decompress(base64.b64decode(blob)).decode('utf-8')
    assert hashlib.sha256(src.encode('utf-8')).hexdigest() == sha
    ns = {}
    exec(compile(src[:src.index("_i1_root = str(globals()")], 'i1_cell', 'exec'), ns)
    cfg = ns['I1_CFG']
    r0, mx = cfg['rank'] - 1, cfg['max_per_molecule']
    new, stats = ns['i1_apply'](sub, te.drop(columns=['inchikey14', 'normalized_smiles']), lib_max)
    n_ins = first = among = 0
    for m, a, b in zip(sub.molecule_id, sub.smiles, new.smiles):
        la, lb = a.split(';'), b.split(';')
        assert la[:r0] == lb[:r0] and len(lb) <= 25, m
        if la == lb:
            continue
        ins = [x for x in lb[r0:r0 + mx] if x not in la]
        assert 1 <= len(ins) <= mx and m not in conf, m
        n_ins += 1
        ks = [key(x) for x in ins]
        first += ks[0] == m
        among += m in ks
    print(path.split('/')[-1][:48], 'cfg', {k: cfg[k] for k in ('rank', 'max_per_molecule')}, 'stats', stats)
    print(f'   receivers with an insert {n_ins}; truth = first insert {first} ({first / max(n_ins, 1):.0%}); '
          f'truth among inserts {among} ({among / max(n_ins, 1):.0%}); ranks above {cfg["rank"]} unchanged for all')
