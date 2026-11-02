"""expA188 SIM-FP stage S2 (D-2026-11-01-05 / -06): build the TPU training kernel = the r2b kernel exactly
(dreamsfp/build_kernel.py launcher, dfp_train.py, phases_v2_r2b.json with only the run name changed), plus one step
before training: the S1 store (E1-simulated spectra, attached as the S1 kernel's output) is appended to the spectrum
cache and to train_structs. Real rows keep their indices (appended at the end), so the frozen evaluator's queries
(evalq.parquet spectrum ids, fold-based extra sets) are unchanged; new structures get fold 'train' (absent from split).

    python EXP/EXP002/simfp/s2_build.py --s1 rafiurrahman01/<S1 kernel slug>
    -> EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-simfp (rafiurrahman01, TPU, internet off)
    python EXP/EXP002/simfp/s2_build.py --owner rhrhrhrhrh --store_ds rhrhrhrhrh/enveda-simfp-s01-store
    -> EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-dfp-v2-simfp (same kernel on the team account; the S1 store
       attached as a private dataset, the md5-checked DreaMS checkpoint from rhrh's own ssl-ckpt kernel)
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DFP = os.path.join(HERE, '..', 'dreamsfp')
sys.path.insert(0, DFP)
import build_kernel as BK                             # noqa: E402

SLUG = 'enveda-exp002-dfp-v2-simfp'
ANCHOR = "CKPT = WORK + '/ssl_model.ckpt'\n"
MERGE = r'''# expA188 SIM-FP (D-2026-11-01-05 / -06): append the E1-simulated store (S1 kernel output) to the training cache
import numpy as np, pandas as pd
SIMD = find_dir('sim_mz.npy')
_sm = json.load(open(SIMD + '/summary.json'))
assert _sm['status'] == 'OK' and _sm['seed'] == 188 and _sm['n_selected'] == 60000, (_sm.get('status'), _sm.get('n_selected'))
for n in ['spec_mz.npy', 'spec_it.npy', 'spec_off.npy', 'spec_meta.parquet', 'train_structs.parquet']:
    if os.path.lexists(f'{WORK}/work/{n}'):
        os.remove(f'{WORK}/work/{n}')
st = pd.read_parquet(PL + '/train_structs.parquet')
assert (st.sid.values == np.arange(len(st))).all()
ss = pd.read_parquet(SIMD + '/sim_structs.parquet')
sm = pd.read_parquet(SIMD + '/sim_meta.parquet')
assert not (set(ss.key) & set(st.key)) and set(sm.key) <= set(ss.key)
nsp = sm.groupby('key').size()
add = pd.DataFrame(dict(inchikey14=ss.key.values, smiles=ss.smiles.values, formula_given=ss.formula.values,
                        n_spec=nsp.reindex(ss.key.values).fillna(0).astype(np.int64).values,
                        n_tims=np.zeros(len(ss), np.int64), libmask=np.zeros(len(ss), np.int64),
                        formula=ss.formula.values, mass=ss.mass.values, n_heavy=np.full(len(ss), -1, np.int64),
                        key=ss.key.values, rawkey=ss.key.values, sid=len(st) + np.arange(len(ss), dtype=np.int64)))
st2 = pd.concat([st, add[st.columns]], ignore_index=True)
assert (st2.sid.values == np.arange(len(st2))).all()
st2.to_parquet(f'{WORK}/work/train_structs.parquet', index=False)
meta = pd.read_parquet(SC + '/spec_meta.parquet')
sm['sid'] = sm.key.map(dict(zip(add.key.values, add.sid.values))).astype(np.int64)
sim_rows = sm.reindex(columns=meta.columns)
m2 = pd.concat([meta, sim_rows], ignore_index=True)
for c in ['sid', 'adduct_ix', 'mode', 'ce_n', 'lib', 'instr']:
    assert not m2[c].isna().any(), c
    m2[c] = m2[c].astype(meta[c].dtype)
m2.to_parquet(f'{WORK}/work/spec_meta.parquet', index=False)
off_r = np.load(SC + '/spec_off.npy'); off_s = np.load(SIMD + '/sim_off.npy')
assert len(off_r) == len(meta) + 1 and len(off_s) == len(sm) + 1
np.save(f'{WORK}/work/spec_off.npy', np.concatenate([off_r, off_s[1:] + off_r[-1]]).astype(off_r.dtype))
for n, s in (('spec_mz.npy', 'sim_mz.npy'), ('spec_it.npy', 'sim_it.npy')):
    r = np.load(SC + '/' + n, mmap_mode='r'); x = np.load(SIMD + '/' + s)
    assert len(r) == off_r[-1] and len(x) == off_s[-1]
    np.save(f'{WORK}/work/{n}', np.concatenate([r, x.astype(r.dtype)]))
log('SIM-FP store appended:', len(sm), 'spectra,', len(add), 'structures,', int(off_s[-1]), 'peaks; real', len(meta),
    'spectra; train_structs', len(st), '->', len(st2))
del meta, m2, st, st2
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--s1', default='', help='owner/slug of the finished S1 kernel (its output holds the store)')
    ap.add_argument('--owner', default='rafiurrahman01')
    ap.add_argument('--store_ds', default='', help='dataset holding the S1 store (instead of --s1)')
    a = ap.parse_args()
    assert BK.LAUNCHER.count(ANCHOR) == 1
    phases = json.load(open(os.path.join(DFP, 'phases_v2_r2b.json')))
    txt = json.dumps(phases).replace('dfp_v2_r2b', 'dfp_v2_simfp')
    phases2 = json.loads(txt)
    # only the run name differs from r2b
    strip = lambda ps: json.loads(json.dumps(ps).replace('dfp_v2_simfp', 'X').replace('dfp_v2_r2b', 'X'))
    assert strip(phases) == strip(phases2)
    pj = os.path.join(HERE, 'phases_v2_simfp.json')
    json.dump(phases2, open(pj, 'w'), indent=1)
    BK.LAUNCHER = BK.LAUNCHER.replace(ANCHOR, MERGE + ANCHOR)
    r2b = json.load(open(os.path.join(DFP, 'kernels', 'enveda-exp002-dfp-v2-r2b', 'kernel-metadata.json')))
    assert bool(a.s1) != bool(a.store_ds), 'give exactly one of --s1 / --store_ds'
    ks = [k.replace('rafiurrahman01/', a.owner + '/') for k in r2b['kernel_sources']] + ([a.s1] if a.s1 else [])
    pre = '' if a.owner == 'rafiurrahman01' else a.owner[:4] + '-'
    out = os.path.join(DFP, 'kernels', pre + SLUG)
    sys.argv = ['build_kernel.py', '--slug', SLUG, '--owner', a.owner, '--phases', pj, '--no_internet',
                '--extra_ds', ','.join(['ahmedberatozer/casmi26-v3-models'] + ([a.store_ds] if a.store_ds else [])),
                '--kernel_sources', ','.join(ks), '--out', out]
    BK.main()
    # trainer = the exact dfp_train.py source embedded in the r2b kernel (later edits there are opt-in, but exact is exact)
    import ast
    r2b_py = open(os.path.join(DFP, 'kernels', 'enveda-exp002-dfp-v2-r2b', 'enveda_exp002_dfp_v2_r2b.py'), encoding='utf-8').read()
    old = [ast.literal_eval(n.value) for n in ast.parse(r2b_py).body
           if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'TRAIN_SRC'][0]
    fn = os.path.join(out, SLUG.replace('-', '_') + '.py')
    code = open(fn, encoding='utf-8').read()
    assert code.startswith('TRAIN_SRC = ')
    code = f'TRAIN_SRC = {old!r}\n' + code.split('\n', 1)[1]
    compile(code, fn, 'exec')
    open(fn, 'w', encoding='utf-8').write(code)
    assert r2b_py.split('\n', 1)[0] == code.split('\n', 1)[0]
    meta = json.load(open(os.path.join(out, 'kernel-metadata.json')))
    assert meta['dataset_sources'] == r2b['dataset_sources'] + ([a.store_ds] if a.store_ds else []), meta['dataset_sources']
    assert meta['enable_tpu'] and not meta['enable_gpu'] and not meta['enable_internet']
    print('S1 store from', a.s1 or a.store_ds, '->', out)


if __name__ == '__main__':
    main()
