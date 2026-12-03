"""Offline code-path test of the PAT1 cell extracted from the built notebooks.

Uses the child-155 commit's submission.csv (reports/val/c155) and a synthetic analog_audit.csv (the commit output has
only analog_cands.json, which holds keys, not SMILES): top_smiles are taken from the pipeline lists (rank 1, rank 3,
absent) so every branch is exercised. Also tests the fail-closed path (no analog_audit.csv -> rank-1-only marker).
usage: python test_pat1_cell.py   (needs rdkit; run with the repo .venv)
"""
import json
import shutil
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
WT = HERE.parents[3]
SUB = WT / 'reports' / 'val' / 'c155' / 'submission.csv'


def cell_of(slug):
    nb = json.loads((HERE / slug / f'{slug}.ipynb').read_text(encoding='utf-8'))
    return ''.join(nb['cells'][-1]['source'])


def run(src, work):
    g = dict(PAT1_WORK=str(work))
    exec(compile(src, 'pat1', 'exec'), g)
    return pd.read_csv(work / 'submission.csv', dtype=str, keep_default_na=False)


sub = pd.read_csv(SUB, dtype=str, keep_default_na=False)
lists = [[s for s in x.split(';') if s] for x in sub.smiles]
rows = []
for i, (m, l) in enumerate(zip(sub.molecule_id, lists)):
    if i % 4 == 0 and len(l) >= 3:
        rows.append(dict(molecule_id=m, direct=0.2, n_nb=2, n_cands=10, top_pred=2.0, top_smiles=l[2], top_sc=0.9))   # in list -> S
    elif i % 4 == 1:
        rows.append(dict(molecule_id=m, direct=0.2, n_nb=2, n_cands=10, top_pred=2.0, top_smiles=l[0], top_sc=0.9))   # same as rank 1
    elif i % 4 == 2:
        rows.append(dict(molecule_id=m, direct=0.95, n_nb=2, n_cands=10, top_pred=3.0, top_smiles='CCCCCCO', top_sc=0.9))  # direct
    elif i % 8 == 3:
        rows.append(dict(molecule_id=m, direct=0.2, n_nb=2, n_cands=10, top_pred=1.0, top_smiles='CCCCCCO', top_sc=0.9))  # below T
    else:
        rows.append(dict(molecule_id=m, direct=0.2, n_nb=2, n_cands=10, top_pred=1.6, top_smiles='CCCCCCCCO', top_sc=0.9))  # new -> S
aud = pd.DataFrame(rows)

for slug in ('enveda-exp002-pat1-c155-analogtop1', 'enveda-exp002-pat1p-c155-promote'):
    src = cell_of(slug)
    work = Path(tempfile.mkdtemp())
    shutil.copy(SUB, work / 'submission.csv')
    aud.to_csv(work / 'analog_audit.csv', index=False)
    res = run(src, work)
    a = json.load(open(work / 'pat1_audit.json'))
    print(slug, {k: a[k] for k in ('S', 'S_in_list', 'same_as_rank1', 'direct', 'below_t', 'selftest')})
    S = {r.molecule_id: r.top_smiles for r in aud.itertuples() if r.direct < 0.8 and r.top_pred >= 1.5}
    for m, before, after, l in zip(sub.molecule_id, sub.smiles, res.smiles, lists):
        top = S.get(m)
        in_S = top is not None and top != l[0]
        if 'analogtop1' in slug:
            assert after == (top if in_S else 'C'), (m, after)
        else:
            if in_S:
                new = after.split(';')
                assert new[0] == top and len(new) <= 25 and new.count(top) == 1
                assert [s for s in new[1:]] == [s for s in l if s != top][:24]
            else:
                assert after == before
    assert a['S'] == sum(1 for m, l in zip(sub.molecule_id, lists) if S.get(m) is not None and S[m] != l[0])
    # fail-closed path: no analog_audit.csv
    work2 = Path(tempfile.mkdtemp())
    shutil.copy(SUB, work2 / 'submission.csv')
    res2 = run(src, work2)
    if 'analogtop1' in slug:
        assert res2.smiles.tolist() == [l[0] for l in lists], 'marker'
    else:
        assert res2.equals(sub), 'promote failure must keep the pipeline file'
    print(slug, 'fail-closed path ok')
print('ALL OK')
