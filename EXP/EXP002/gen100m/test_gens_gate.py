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

# gen-M fake: argv = code models fold0 pool c3gen test request out; RNN groups scored as above, plus a planted one-step
# product per database: heptanol (score 99, a128) when the list holds 2-hexanol, a glucoside-like product for the smoke db
FAKE_RUNNER_M = r'''import json, sys
req = json.load(open(sys.argv[7]))
PLANT = {'OCC1OC(O)C(O)C(O)C1O': 50.0, 'CCCCCCO': 40.0, 'CC(C)CC(C)O': 30.0}
PLANT_F = {'CCCCCCO': 0.9, 'CCCCCCCO': 0.0}   # MetFrag-lite: strongly prefers 1-hexanol over the planted heptanol product
scores, info = {}, {}
for m, r in req.items():
    out = [[c, PLANT.get(c, float(-i)), n, 'rnn'] for i, (c, n, h) in enumerate(r['rnn'])]
    prods = []
    if 'CCCCC(C)O' in r['db']:
        prods.append(['CCCCCCCO', 99.0, 0.0, 'a128'])
    if r.get('target') == 448.100561:
        prods.append(['OCC1OC(Oc2cc(O)c3c(=O)cc(-c4ccc(O)c(O)c4)oc3c2)C(O)C(O)C1O', 5.0, 0.0, 'c3t'])
    rows = out + prods
    fi = {}
    if len(sys.argv) > 10 and len(rows) >= 2:
        import math, os
        assert os.path.exists(os.path.join(sys.argv[9], 'frag_rescore.py')), 'cell did not write frag_rescore.py'
        beta = float(sys.argv[10])
        sv = [x[1] for x in rows]
        mu = sum(sv) / len(sv)
        sd = (sum((x - mu) ** 2 for x in sv) / len(sv)) ** 0.5
        cc = [(x[1] - mu) / (sd + 1e-9) + beta * math.log1p(x[2]) for x in rows]
        head = sorted(range(len(rows)), key=lambda i: -cc[i])[:50]
        for i, x in enumerate(rows):
            x.append(PLANT_F.get(x[0], 0.1) if i in head else None)
        fi = dict(frag_head=len(head), frag_finite=len(head))
    scores[m] = rows
    info[m] = dict(c3t=sum(p[3] == 'c3t' for p in prods), a128=sum(p[3] == 'a128' for p in prods), **fi)
json.dump(dict(scores=scores, info=info, diag=dict(molecules=len(scores), models=3, no_logits=0)), open(sys.argv[8], 'w'))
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


def make_env(tmp, with_evidence=True, with_gen=True, gen=None, with_c3gen=True):
    inp = tmp / 'input'
    (inp / 'v4g/casmi26-v2-pool').mkdir(parents=True)
    (inp / 'v4g/casmi26-v2-pool/pool_fp.npy').write_text('')
    if with_c3gen:
        (inp / 'casmi26-c3gen').mkdir()
        (inp / 'casmi26-c3gen/c3gen.py').write_text('')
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


FRAG_SRC = (BUILDER.parent / 'expA227/frag_rescore.py').read_text(encoding='utf-8')


def run(v, k=2, gate=None, nform=1, nbt0=None, is_rerun=None, tau=None, arb_min=None, n_ins=1, frag=False, **env):
    tmp = Path(tempfile.mkdtemp())
    try:
        inp, root = make_env(tmp, **env)
        cell = (b.CELL.replace('__TAG__', v.upper()).replace('__V__', v).replace('__K__', str(k))
                .replace('__BETA__', repr(0.25)).replace('__GATE__', repr(gate)).replace('__NFORM__', str(nform))
                .replace('__TAU__', repr(tau)).replace('__NINS__', str(n_ins)).replace('__FRAG__', repr(frag))
                .replace('__FRAGSRC__', repr(FRAG_SRC if frag else None)).replace('__RUNNER__', repr(FAKE_RUNNER_M if v in ('g1tm', 'g2m', 'g25m') else FAKE_RUNNER)))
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

# merged g-route (expA226 PASS, D-2026-11-22-11): RNN groups of the rank-1 formula + one-step products of the base list
L, a, same = run('g1tm', is_rerun=True)
print('g1tm', L, {k: a.get(k) for k in ('requested', 'chosen', 'chosen_src', 'gen_main', 'candidates')})
check('g1tm m3: planted transform product beats the RNN groups', L['m3'] == ['CCCCCCCO'])
check('g1tm m2: planted RNN glucose (not in list) chosen', L['m2'] == ['OCC1OC(O)C(O)C(O)C1O'])
check('g1tm m1: in-list planted glucose skipped (scorer key) -> another candidate', len(L['m1']) == 1 and L['m1'][0] not in BASE['m1'])
check('g1tm m6: no RNN groups, no product -> CCO', L['m6'] == ['CCO'])
check('g1tm requests every molecule with a list (8) and records product sources', a['requested'] == 8 and a.get('chosen_src', {}).get('a128', 0) >= 3 and a['gen_main']['products'] >= 3)
L, a, same = run('g2m', k=3, is_rerun=True)
print('g2m k3', L)
check('g2m k3 m3: product inserted at rank 3', L['m3'] == BASE['m3'] + ['CCCCCCCO'])
check('g2m k3 m4: one-item list too short for rank 3 -> unchanged', L['m4'] == BASE['m4'])
L, a, same = run('g2m', k=3, n_ins=2, is_rerun=True)
print('g2m k3 x2', L['m3'], a.get('inserted'), a.get('inserted_items'))
check('g2m k3 x2 m3: two new candidates (product, then best RNN group) at ranks 3-4', L['m3'] == BASE['m3'] + ['CCCCCCCO', 'CCCCCCO'])
print('g2m k3 x2 m1', L['m1'])
check('g2m x2: 1-2 inserts per qualifying molecule (scorer-key duplicates skipped), every list <= 25',
      a['inserted'] <= a['inserted_items'] <= 2 * a['inserted'] and all(len(v) <= 25 for v in L.values()))
check('g2m x2 m1: open-chain ketose shares the scorer key of the in-list aldose (tautomer) -> only the inositol is new',
      L['m1'] == BASE['m1'] + ['OC1C(O)C(O)C(O)C(O)C1O'])
L, a, same = run('g2m', k=3, frag=True, is_rerun=True)
print('g2m frag k3', L['m3'], {k_: a.get(k_) for k_ in ('frag_reordered', 'frag_changed_first', 'gen_main')})
check('g2m MetFrag order: hexanol (MetFrag 0.9) overtakes the heptanol product (MetFrag 0.0) at rank 3', L['m3'] == BASE['m3'] + ['CCCCCCO'])
check('g2m MetFrag order: reordered every molecule with candidates, pick changed where MetFrag disagrees, head counted',
      a.get('frag_reordered', 0) >= 6 and a.get('frag_changed_first', 0) >= 3 and a['gen_main'].get('frag_head', 0) > 0)
L, a, same = run('g1tm', frag=True, is_rerun=True)
check('g1tmf m3: MetFrag order picks hexanol, not the heptanol product', L['m3'] == ['CCCCCCO'] and a.get('frag_reordered', 0) >= 6)
L, a, same = run('g2m', k=3, n_ins=3, frag=True, is_rerun=True)
check('g2m MetFrag x3 m3: hexanol, heptanol, 4-methyl-2-pentanol at ranks 3-5', L['m3'] == BASE['m3'] + ['CCCCCCO', 'CCCCCCCO', 'CC(C)CC(C)O'])
L1f, a1f, _ = run('g2m', k=3, frag=True, is_rerun=False)
check('g2m MetFrag commit: smoke ran with MetFrag values', a1f.get('gen_smoke', {}).get('frag_head', 0) > 0 and a1f.get('gen_smoke', {}).get('products', 0) >= 1)
L, a, same = run('g2s', k=3, n_ins=1, is_rerun=True)
check('g2s unaffected by the multi-insert code (single insert at rank 3)', L['m2'] == BASE['m2'] + ['OCC1OC(O)C(O)C(O)C1O'])
L, a, same = run('g25m', n_ins=25, is_rerun=True)
print('g25m', L, a.get('bests_src'), a.get('g25m_len'))
check('g25m m3: every new merged candidate in merged order (product, then RNN groups), base list excluded',
      L['m3'] == ['CCCCCCCO', 'CCCCCCO', 'CC(C)CC(C)O'])
check('g25m m1: in-list structures and scorer-key duplicates excluded', L['m1'] == ['OC1C(O)C(O)C(O)C(O)C1O'])
check('g25m m6: no candidates -> CCO', L['m6'] == ['CCO'])
check('g25m: lists 1-25 long, first item = g1tm item everywhere', all(1 <= len(v) <= 25 for v in L.values())
      and all(L[m][0] == run('g1tm', is_rerun=True)[0][m][0] for m in L))
L2, a2, _ = run('g25m', n_ins=25, is_rerun=False)
check('g25m commit: smoke generation ran (products > 0)', a2.get('gen_smoke', {}).get('products', 0) >= 1)
L1, a1, _ = run('g1tm', is_rerun=False)
print('g1tm smoke', a1.get('smoke'), a1.get('gen_smoke'))
check('g1tm commit: smoke ran a generation on the flavone db (products > 0, finite scores)',
      a1.get('smoke', {}).get('molecules') == 1 and a1['smoke']['finite_share'] == 1.0 and a1.get('gen_smoke', {}).get('products', 0) >= 1)
check('g1tm commit: lists identical to the rerun output', L1 == run('g1tm', is_rerun=True)[0])
L, a, same = run('g1tm', is_rerun=True, with_c3gen=False)
check('g1tm without DeeperNet code -> GENS FAILED, submission byte-identical', same and 'GENS FAILED' in a.get('status', ''))
L, a, same = run('g1tm', nbt0=time.time() - 8.3 * 3600)
check('g1tm time guard -> GENS FAILED, submission byte-identical', same and 'GENS FAILED' in a.get('status', ''))
print('ALL PASS' if ok else 'SOME FAILED')
