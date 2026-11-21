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
    'm7': ['CCCCC(C)O', 'OCC(O)C(O)C(O)C(=O)CO'],                      # two formulas: hexanol rank 1, sugar rank 2
    'm8': ['CCCCC(C)O', 'CCCCCCO'],                                    # arbiter: same formula, planted rank 2 -> swap
}
LIB = {'m1': 0.2, 'm2': 0.95, 'm3': 0.5, 'm4': 0.1, 'm6': float('nan')}   # m5 missing
GEN = pd.DataFrame([
    ('OCC1OC(O)C(O)C(O)C1O', 'C6H12O6', 'tA', 100), ('OCC(O)C(O)C(O)C(O)C=O', 'C6H12O6', 'tB', 80),
    ('OCC(O)C(O)C(O)C(=O)CO', 'C6H12O6', 'tC', 60), ('OC1C(O)C(O)C(O)C(O)C1O', 'C6H12O6', 'tD', 5),
    ('CCCCCCO', 'C6H14O', 'tE', 10), ('CCCCC(C)O', 'C6H14O', 'tF', 90), ('CC(C)CC(C)O', 'C6H14O', 'tG', 20),
    ('CCCCCCCCCCCCCC(=O)O', 'C15H22O3', 'tS1', 7), ('CCCCCCCCCCCCC(=O)O', 'C15H22O3', 'tS2', 3),   # smoke formula rows
], columns=['canon', 'formula', 'taut', 'n'])


def _hat(s):
    from rdkit import Chem
    from rdkit.Chem import rdMolHash
    m = Chem.MolFromSmiles(s)
    Chem.RemoveStereochemistry(m)
    return rdMolHash.MolHash(Chem.Mol(m), rdMolHash.HashFunction.HetAtomTautomer)


GEN2 = GEN.copy()   # arbiter tests: the real index identity (HetAtomTautomer hash), so the rank-1 / rank-2 counts are looked up
GEN2['taut'] = GEN2['canon'].map(_hat)


def make_env(tmp, with_evidence=True, with_gen=True, gen=None):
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
        (GEN if gen is None else gen).to_parquet(inp / 'gen/gen_index.parquet')
    root = tmp / 'working'
    root.mkdir()
    pd.DataFrame({'molecule_id': list(BASE), 'smiles': [';'.join(v) for v in BASE.values()]}).to_csv(root / 'submission.csv', index=False)
    if with_evidence:
        rows = []
        for m, v in LIB.items():
            rows += [(m, v), (m, (v - 0.1) if v == v else v)]
        pd.DataFrame(rows, columns=['molecule_id', 'library_max']).to_parquet(root / 'frozen_candidate_evidence.parquet')
    return inp, root


def run(v, k=2, gate=None, nform=1, nbt0=None, is_rerun=None, tau=None, arb_min=None, **env):
    tmp = Path(tempfile.mkdtemp())
    try:
        inp, root = make_env(tmp, **env)
        cell = (b.CELL.replace('__TAG__', v.upper()).replace('__V__', v).replace('__K__', str(k))
                .replace('__BETA__', repr(0.25)).replace('__GATE__', repr(gate)).replace('__NFORM__', str(nform))
                .replace('__TAU__', repr(tau)).replace('__RUNNER__', repr(FAKE_RUNNER)))
        if arb_min is not None:
            assert '_S_ARB_MIN = 50' in cell
            cell = cell.replace('_S_ARB_MIN = 50', f'_S_ARB_MIN = {arb_min}')
        cell = cell.replace("'/kaggle/input/**/'", repr(inp.as_posix() + '/**/')).replace("_S_Path('/kaggle/input')", f"_S_Path({inp.as_posix()!r})")
        before = (root / 'submission.csv').read_bytes()
        g = {'ROOT': str(root), '__name__': '__main__'}
        if nbt0 is not None:
            g['NB_T0'] = nbt0
        if is_rerun is not None:
            g['IS_RERUN'] = is_rerun
        exec(compile(cell, 'cell', 'exec'), g)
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
import time
L, a, same = run('g1ts', nform=1)
check('nform 1: m7 searches only the rank-1 formula (hexanol)', L['m7'] == ['CCCCCCO'])
L, a, same = run('g1ts', nform=3)
print('g1ts nform3', L, {k: a[k] for k in ('requested', 'candidates', 'nform')})
check('nform 3: m7 pools both formulas -> planted glucose wins', L['m7'] == ['OCC1OC(O)C(O)C(O)C1O'])
check('nform 3: single-formula molecules unchanged (m3 hexanol)', L['m3'] == ['CCCCCCO'])
L, a, same = run('g1ts', nbt0=time.time() - 8.3 * 3600)
check('time guard: 8.3 h elapsed -> GENS FAILED, submission byte-identical', same and 'GENS FAILED' in a.get('status', ''))
L, a, same = run('g1ts', nbt0=time.time() - 1.0 * 3600)
check('time guard: 1 h elapsed -> runs normally', L['m2'] == ['OCC1OC(O)C(O)C(O)C1O'] and a.get('left_s_before_main', 0) > 20000)
L0, a0, _ = run('g1ts', is_rerun=True)
L1, a1, _ = run('g1ts', is_rerun=False)
print('smoke', a1.get('smoke'))
check('rerun: no smoke test', 'smoke' not in a0)
check('commit: smoke test ran the runner on the smoke formula', a1.get('smoke', {}).get('molecules') == 1 and a1['smoke']['finite_share'] == 1.0 and a1['smoke']['candidates'] == 2)
check('commit: output identical to the rerun output (smoke does not touch lists)', L0 == L1)
L2, a2, _ = run('stakeG', gate=0.7, with_gen=False, is_rerun=False)
check('stakeG commit: no smoke, no generated index needed', 'smoke' not in a2 and a2['gen_rows'] == 0)

# head arbiter (D-2026-11-22-08): ranks 1-2 with one formula, z over the formula's generated groups + both, + 0.25 ln(1 + n)
L, a, same = run('arbS', tau=0.5, arb_min=2, gen=GEN2, is_rerun=True)
print('arbS', L, {k: a.get(k) for k in ('arb_same_formula', 'arb_eligible', 'arb_fired', 'arb_counted', 'arb_margin_q', 'tau')})
check('arbS m8 same formula, rank 2 planted -> rank 2 alone', L['m8'] == ['CCCCCCO'])
check('arbS m3 same formula, rank 2 weaker -> rank 1 alone', L['m3'] == [BASE['m3'][0]])
check('arbS m1 same formula (sugar), rank 1 planted -> rank 1 alone', L['m1'] == [BASE['m1'][0]])
check('arbS m7 / m5 / m2 different formulas -> rank 1 alone', all(L[m] == [BASE[m][0]] for m in ('m7', 'm5', 'm2')))
check('arbS m4 / m6 one-item lists -> that item', L['m4'] == BASE['m4'] and L['m6'] == BASE['m6'])
check('arbS counts: eligible m1 m3 m8, fired 1, rank-1/2 counts found by hash', a['arb_eligible'] == 3 and a['arb_fired'] == 1 and a['arb_counted'] == 3)
L, a, same = run('arbS', tau=0.5, gen=GEN2, is_rerun=True)
check('arbS with the real minimum (50 groups) -> nothing eligible -> rank 1 everywhere', a['arb_eligible'] == 0 and all(L[m] == [BASE[m][0]] for m in BASE))
L, a, same = run('arbS', tau=50.0, arb_min=2, gen=GEN2, is_rerun=True)
check('arbS huge margin -> never fires', a['arb_fired'] == 0 and L['m8'] == [BASE['m8'][0]])
L, a, same = run('arb2', tau=0.5, arb_min=2, gen=GEN2, is_rerun=True)
print('arb2', L)
check('arb2 m8 swapped, rest of list kept', L['m8'] == ['CCCCCCO', 'CCCCC(C)O'])
check('arb2 every other list unchanged', all(L[m] == BASE[m] for m in BASE if m != 'm8'))
L1, a1, _ = run('arbS', tau=0.5, arb_min=2, gen=GEN2, is_rerun=False)
check('arbS commit: smoke ran, lists identical to the rerun output', a1.get('smoke', {}).get('molecules') == 1 and L1 == run('arbS', tau=0.5, arb_min=2, gen=GEN2, is_rerun=True)[0])
L, a, same = run('arbS', tau=0.5, arb_min=2, gen=GEN2, nbt0=time.time() - 8.3 * 3600)
check('arbS time guard -> GENS FAILED, submission byte-identical', same and 'GENS FAILED' in a.get('status', ''))
print('ALL PASS' if ok else 'SOME FAILED')
