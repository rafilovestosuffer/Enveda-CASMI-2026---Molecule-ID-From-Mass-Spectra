"""Quick look (30 Nov 2026, not pre-registered, no child): mathleteutd's public 'linked-neighbour analogue' rule (i1, notebook
mathleteutd/casmi26-virtual-nps-neighbour-analogues, cell 55, read 30 Nov) on the 250 enveda-np-examples with ORACLE parents
(every molecule's true structure stands for its rank 1 and every molecule counts as library-confident as a parent, none as a
receiver), against the WTG numbers of scripts/wtg_block_test.py. Uses i1's own functions (exec of the cell's code, nothing
changed) for spectra, edges, edits and neutral mass. Reports molecules offered >= 1 product, truth among all offers, truth among
the first 2 offers in i1's order (edit-table order; what i1 inserts at rank 3 when the list does not hold them).
Mode 'derive' (2nd arg) swaps i1's 16-edit table for the tier's derive.py transform table (46 one-step transforms, all sites;
tmp/casmi_code/casmi/derive.py, same file as on Kaggle), everything else unchanged; first-2 order = derive.py table order.
usage: python scripts/i1_vs_wtg_oracle.py <path to the pulled notebook> [i1|derive]
"""
import json
import sys
import time

import pyarrow.parquet as pq

ROOT = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
nb = json.load(open(sys.argv[1], encoding='utf-8'))
src = ''.join(nb['cells'][55]['source'])
src = src[:src.index("_i1_root = str(globals()")]
ns = {}
exec(compile(src, 'i1_cell', 'exec'), ns)
MODE = sys.argv[2] if len(sys.argv) > 2 else 'i1'
if MODE == 'derive':
    from rdkit.Chem import AllChem
    dsrc = open(f'{ROOT}/tmp/casmi_code/casmi/derive.py', encoding='utf-8').read().replace('from . import chem', 'chem = None')
    dns = {}
    exec(compile(dsrc, 'derive.py', 'exec'), dns)
    ns['I1_EDITS'] = {k: v[0] for k, v in dns['_TRANSFORMS'].items()}
    _chem0 = ns['_i1_chem']
    def _chem_derive():
        Chem, _, Desc = _chem0()
        return Chem, {k: AllChem.ReactionFromSmarts(v) for k, v in ns['I1_EDITS'].items()}, Desc
    ns['_i1_chem'] = _chem_derive
print('mode', MODE, 'edits', len(ns['I1_EDITS']), flush=True)
te = pq.read_table(f'{ROOT}/data/raw/train.parquet', filters=[('ingest_lib', '=', 'enveda-np-examples')],
                   columns=['inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']).to_pandas()
te['molecule_id'] = te.inchikey14.astype(str)
truth = te.drop_duplicates('inchikey14').set_index('inchikey14').normalized_smiles.to_dict()
t0 = time.time()
for tau, mp in ((0.6, 6), (0.2, 4)):
    SP = ns['_i1_spectra'](te)
    E = ns['_i1_edges'](SP, tau, mp)
    neutral = ns['_i1_neutral'](te)
    Chem, rxns, Desc = ns['_i1_chem']()
    cache, offers = {}, {}
    for x, y in E:
        for A, B in ((x, y), (y, x)):
            if B not in neutral:
                continue
            pm = neutral[B]
            for k, (mw, smi) in ns['_i1_products'](Chem, rxns, Desc, truth[A], cache).items():
                if abs(mw - pm) / pm * 1e6 <= 10.0 and k != A:
                    offers.setdefault(B, {}).setdefault(k, smi)
    hit_any = sum(1 for b, o in offers.items() if b in o)
    hit2 = sum(1 for b, o in offers.items() if b in list(o)[:2])
    r = dict(mode=MODE, tau=tau, min_peaks=mp, molecules=len(truth), with_spectra=len(SP), edges=len(E), offered=len(offers),
             truth_in_offers=hit_any, truth_in_first2=hit2, offers_median=sorted(len(o) for o in offers.values())[len(offers) // 2] if offers else 0,
             seconds=round(time.time() - t0))
    print(json.dumps(r), flush=True)
