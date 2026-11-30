"""Commit check for an i1 child against its parent's commit file (D-2026-11-30-06 (3), 30 Nov 2026).

usage: python scripts/i1_commit_check.py CHILD_SUBMISSION PARENT_SUBMISSION CHILD_LOG OUT_JSON [--truth tmp/dummy_truth.parquet]

Required (exit 1 otherwise):
  - same molecule_id set;
  - ranks above --rank (default 3) identical for every molecule;
  - every row equals parent[:rank-1] + up to --maxper inserted structures + the parent's later ranks without the inserted ones, in order
    (cut to the child's length);
  - the log has '[i1] self-test:' with a product count and '[i1] linked-neighbour analogues:', and no 'Traceback'.
Advisory: visible-test MRR@25 of both files on the dummy truths (InChIKey-14 of the metric's RDKit), rows changed, inserts.
"""
import argparse
import json
import re
import sys

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument('child'); ap.add_argument('parent'); ap.add_argument('log'); ap.add_argument('out')
ap.add_argument('--truth', default='C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/dummy_truth.parquet')
ap.add_argument('--rank', type=int, default=3, help='insert rank of the variant (D-2026-11-30-08)')
ap.add_argument('--maxper', type=int, default=2)
a = ap.parse_args()

c = pd.read_csv(a.child, dtype=str).set_index('molecule_id').smiles.fillna('')
p = pd.read_csv(a.parent, dtype=str).set_index('molecule_id').smiles.fillna('')
res = {'rows': len(c), 'same_ids': set(c.index) == set(p.index)}
bad, changed, n_ins = [], 0, 0
for m in p.index:
    lc, lp = c.get(m, '').split(';'), p[m].split(';')
    if lc == lp:
        continue
    changed += 1
    r0 = a.rank - 1
    if lc[:r0] != lp[:r0]:
        bad.append((m, f'ranks above {a.rank} changed')); continue
    ok = False
    for k in range(1, a.maxper + 1):
        ins = lc[r0:r0 + k]
        rest = [x for x in lp[r0:] if x not in ins]
        if lc[r0 + k:] == rest[:len(lc) - r0 - k]:
            ok = True; n_ins += k; break
    if not ok:
        bad.append((m, 'not an i1 insert'))
res.update(changed_rows=changed, inserted=n_ins, bad=bad[:20], n_bad=len(bad))

log = open(a.log, encoding='utf-8', errors='replace').read()
st = re.search(r'\[i1\] self-test:[^\n"]*', log)
au = re.search(r'\[i1\] linked-neighbour analogues:[^\n"]*', log)
res.update(selftest=st.group(0)[:200] if st else None, audit=au.group(0)[:400] if au else None,
           traceback='Traceback' in log)

try:
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    t = pd.read_parquet(a.truth)
    if 'molecule_id' not in t.columns:
        t = t.reset_index()
    col = 'truth_key' if 'truth_key' in t else [x for x in t.columns if 'inchikey' in x.lower()][0]
    truth = dict(zip(t['molecule_id'], t[col].str[:14]))
    memo = {}

    def k14(s):
        if s not in memo:
            mol = Chem.MolFromSmiles(s) if s else None
            memo[s] = Chem.MolToInchiKey(mol)[:14] if mol is not None else None
        return memo[s]

    def mrr(ser):
        tot = 0.0
        for m, v in ser.items():
            if m not in truth:
                continue
            for r, s in enumerate(v.split(';')[:25], 1):
                if k14(s) == truth[m]:
                    tot += 1 / r; break
        return round(tot / sum(m in truth for m in ser.index), 4)
    res.update(visible_mrr_child=mrr(c), visible_mrr_parent=mrr(p))
except Exception as e:  # advisory only
    res['visible_mrr_error'] = repr(e)[:200]

res['ok'] = bool(res['same_ids'] and not bad and res['selftest'] and re.search(r'\d', res['selftest'] or '')
                 and res['audit'] and not res['traceback'])
json.dump(res, open(a.out, 'w'), indent=1)
print(json.dumps(res, indent=1))
sys.exit(0 if res['ok'] else 1)
