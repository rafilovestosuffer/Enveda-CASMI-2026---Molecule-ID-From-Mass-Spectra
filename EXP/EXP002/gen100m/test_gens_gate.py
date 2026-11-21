"""Synthetic test of the gen-S cell variants (g1ts, g1tsG, stakeG, g2s, g2sG) with a fake runner and fake inputs."""
import importlib.util
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

BUILDER = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location('b', BUILDER)
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

FAKE_RUNNER = r'''import json, sys
req = json.load(open(sys.argv[6]))
PLANT = {'OCC1OC(O)C(O)C(O)C1O': 50.0, 'CCCCCCO': 40.0, 'CC(C)CC(C)O': 30.0}
out = {m: [PLANT.get(s, float(-i)) for i, s in enumerate(v)] for m, v in req.items()}
json.dump(dict(scores=out, diag=dict(molecules=len(out), models=3, no_logits=0, fp_fail=0)), open(sys.argv[7], 'w'))
'''

# base lists: rank-1 formulas C6H12O6 (glucose isomers) and C6H14O (hexanols)
BASE = {
    'm1': ['OCC1OC(O)C(O)C(O)C1O', 'OCC(O)C(O)C(O)C(O)C=O'],          # planted best already in list -> must pick next
    'm2': ['OCC(O)C(O)C(O)C(=O)CO', 'OCC1OC(O)C(O)C1O'],               # planted glucose not in list -> pick it
    'm3': ['CCCCC(C)O', 'CCCC(C)CO'],                                  # hexanol; planted CCCCCCO
    'm4': ['CCCCC(C)O'],                                               # short list (len 1)
    'm5': ['CC(C)(C)C(C)O', 'CCCCCC'],                                 # gate: missing evidence -> outside
    'm6': ['CCCCCC(C)C'],                                              # formula without generated structures
}
LIB = {'m1': 0.2, 'm2': 0.95, 'm3': 0.5, 'm4': 0.1, 'm6': float('nan')}   # m5 missing
GEN = pd.DataFrame([
    ('OCC1OC(O)C(O)C(O)C1O', 'C6H12O6', 'tA', 100), ('OCC(O)C(O)C(O)C(O)C=O', 'C6H12O6', 'tB', 80),
    ('OCC(O)C(O)C(O)C(=O)CO', 'C6H12O6', 'tC', 60), ('OC1C(O)C(O)C(O)C(O)C1O', 'C6H12O6', 'tD', 5),
    ('CCCCCCO', 'C6H14O', 'tE', 10), ('CCCCC(C)O', 'C6H14O', 'tF', 90), ('CC(C)CC(C)O', 'C6H14O', 'tG', 20),
], columns=['canon', 'formula', 'taut', 'n'])


def make_env(tmp, with_evidence=True, with_gen=True):
    inp = tmp / 'input'
    (inp / 'casmi26-v3-models/code/casmi').mkdir(parents=True)
    (inp / 'casmi26-v3-models/code/casmi/engine.py').write_text('')
    (inp / 'casmi26-v3-models/models').mkdir(parents=True)
    (inp / 'casmi26-v3-models/models/ranker_0.pkl').write_text('')
    (inp / 'pool').mkdir()
    (inp / 'pool/pool_meta.parquet').write_text('')
    (inp / 'fpnet_fold0.pt').write_text('')
    (inp / 'enveda-mass-spectra').mkdir()
    pd.DataFrame({'molecule_id': list(BASE)}).to_parquet(inp / 'enveda-mass-spectra/test.parquet')
    if with_gen:
        (inp / 'gen').mkdir()
        GEN.to_parquet(inp / 'gen/gen_index.parquet')
    root = tmp / 'working'
    root.mkdir()
    pd.DataFrame({'molecule_id': list(BASE), 'smiles': [';'.join(v) for v in BASE.values()]}).to_csv(root / 'submission.csv', index=False)
    if with_evidence:
        rows = []
        for m, v in LIB.items():
            rows += [(m, v), (m, (v - 0.1) if v == v else v)]
        pd.DataFrame(rows, columns=['molecule_id', 'library_max']).to_parquet(root / 'frozen_candidate_evidence.parquet')
    return inp, root


def run(v, k=2, gate=None, **env):
    tmp = Path(tempfile.mkdtemp())
    try:
        inp, root = make_env(tmp, **env)
        cell = (b.CELL.replace('__TAG__', v.upper()).replace('__V__', v).replace('__K__', str(k))
                .replace('__BETA__', repr(0.25)).replace('__GATE__', repr(gate)).replace('__RUNNER__', repr(FAKE_RUNNER)))
        cell = cell.replace("'/kaggle/input/**/'", repr(inp.as_posix() + '/**/')).replace("_S_Path('/kaggle/input')", f"_S_Path({inp.as_posix()!r})")
        before = (root / 'submission.csv').read_bytes()
        exec(compile(cell, 'cell', 'exec'), {'ROOT': str(root), '__name__': '__main__'})
        out = pd.read_csv(root / 'submission.csv', dtype=str, keep_default_na=False)
        audit = json.loads((root / 'gens_audit.json').read_text())
        return dict(zip(out.molecule_id, out.smiles.str.split(';'))), audit, before == (root / 'submission.csv').read_bytes()
    finally:
        shutil.rmtree(tmp)


ok = True
def check(name, cond):
    global ok
    ok &= bool(cond)
    print(('PASS ' if cond else 'FAIL ') + name)

L, a, same = run('g1ts')
print('g1ts', L, {k: a[k] for k in ('requested', 'chosen', 'gate', 'gated')})
check('g1ts m1 skips in-list planted best -> next best by z+beta ln(1+n) not in list', L['m1'] != ['OCC1OC(O)C(O)C(O)C1O'] and len(L['m1']) == 1 and L['m1'][0] not in BASE['m1'])
check('g1ts m2 picks planted glucose', L['m2'] == ['OCC1OC(O)C(O)C(O)C1O'])
check('g1ts m3 picks planted hexanol', L['m3'] == ['CCCCCCO'])
check('g1ts m6 no generated -> CCO', L['m6'] == ['CCO'])
check('g1ts no gate', a['gate'] is None and a['gated'] is None)

L, a, same = run('g1tsG', gate=0.7)
print('g1tsG', L, {k: a[k] for k in ('requested', 'chosen', 'gate', 'gated')})
check('g1tsG m2 outside gate (lib 0.95) -> CCO', L['m2'] == ['CCO'])
check('g1tsG m3 inside gate -> planted hexanol', L['m3'] == ['CCCCCCO'])
check('g1tsG m5 missing evidence -> outside -> CCO', L['m5'] == ['CCO'])
check('g1tsG m6 NaN evidence -> outside -> CCO', L['m6'] == ['CCO'])
check('g1tsG gated = m1, m3, m4', a['gated'] == 3 and a['requested'] == 3)

L, a, same = run('stakeG', gate=0.7, with_gen=False)
print('stakeG', L, {k: a[k] for k in ('requested', 'chosen', 'gate', 'gated', 'gen_rows')})
check('stakeG inside gate keeps base lists', L['m1'] == BASE['m1'] and L['m3'] == BASE['m3'] and L['m4'] == BASE['m4'])
check('stakeG outside gate -> CCO', L['m2'] == ['CCO'] and L['m5'] == ['CCO'] and L['m6'] == ['CCO'])
check('stakeG reads no generated index (none attached) and runs no runner', a['gen_rows'] == 0 and a['runner'] is None)

L, a, same = run('g2s', k=3)
print('g2s k3', L)
check('g2s k3 m2 inserted at rank 3 (list of 2 -> len 3)', L['m2'] == BASE['m2'] + ['OCC1OC(O)C(O)C(O)C1O'])
check('g2s k3 m4 too short for rank 3 -> unchanged', L['m4'] == BASE['m4'])

L, a, same = run('g2sG', k=1, gate=0.7)
print('g2sG k1', L)
check('g2sG k1 m3 inside gate -> rank 1', L['m3'] == ['CCCCCCO'] + BASE['m3'])
check('g2sG k1 m4 inside gate -> rank 1 on a 1-item list', L['m4'] == ['CCCCCCO'] + BASE['m4'])
check('g2sG k1 m2 outside gate -> unchanged', L['m2'] == BASE['m2'])

L, a, same = run('g1tsG', gate=0.7, with_evidence=False)
check('g1tsG without evidence file -> GENS FAILED, submission byte-identical', same and 'GENS FAILED' in a.get('status', ''))
print('ALL PASS' if ok else 'SOME FAILED')
