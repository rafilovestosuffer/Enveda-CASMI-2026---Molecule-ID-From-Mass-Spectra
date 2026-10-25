"""expA176 own-NRR (D-2026-10-25-04): our own training of the public spectrum -> molecule contrastive model behind the 0.466
frontier (sanpier/casmi-spectrum-model-v1; its features.py / model.py / prepare.py / train.py, public in that dataset), with
every enveda-np-examples molecule and every HOLD-180 molecule held out (1,450 InChIKey14, `holdout_ik14.txt`), so the
rerank weight can be measured on our own NP / HOLD panels instead of taken untuned. sanpier trained 16 epochs x 500 steps
(~5 GPU minutes; loss still falling): the variants here test whether longer training helps.

Two kernels (team account rhrhrhrhrh, internet on: training kernels only, never a scoring kernel):
  nrr-prep  (CPU): sanpier's prepare() on train.parquet with a 4-process RDKit structure cache; then our split override
                   (validation = the 1,450 held-out molecules, matched by sanpier's own key of their SMILES). Output: cache/.
  nrr-train (GPU): train_stage() without refit for E16 (sanpier's recipe) and ELONG (200 epochs, patience 8, 2.5 h cap);
                   checkpoints + training histories + validation diagnostics per variant.
Patch to sanpier's code (logged): 'normalized_smiles' added to prepare.ALIASES['smiles'] (the published alias list has no
column of train.parquet). Nothing else changed.
    .venv/Scripts/python.exe EXP/EXP002/nrr/build.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'EXP/EXP002/nrr/sanpier_src'
HERE = ROOT / 'EXP/EXP002/nrr'
OWNER = 'rhrhrhrhrh'
code = {n: (SRC / n).read_text(encoding='utf-8') for n in ('features.py', 'model.py', 'prepare.py', 'train.py')}
old = "ALIASES={'smiles':['smiles','canonical_smiles'],"
assert code['prepare.py'].count(old) == 1
code['prepare.py'] = code['prepare.py'].replace(old, "ALIASES={'smiles':['smiles','canonical_smiles','normalized_smiles'],")
CFG = json.loads((SRC / 'config.json').read_text())
HOLD = [l.strip() for l in (HERE / 'holdout_ik14.txt').read_text().splitlines() if l.strip()]
assert len(HOLD) == 1450

HEAD = ('# expA176 own-NRR (D-2026-10-25-04). Model / feature / prep / training code: sanpier, Kaggle dataset\n'
        '# sanpier/casmi-spectrum-model-v1 (public); one alias patch in prepare.py (normalized_smiles). See EXP/EXP002/nrr/build.py.\n'
        'import os, sys, json, time, subprocess\n'
        'from pathlib import Path\n'
        f'SRC = {json.dumps(code)}\n'
        f'CFG0 = {CFG!r}\n'
        "CODE = Path('/kaggle/working/code'); CODE.mkdir(parents=True, exist_ok=True)\n"
        'for _n, _t in SRC.items():\n'
        '    (CODE / _n).write_text(_t)\n'
        'sys.path.insert(0, str(CODE))\n'
        "TRAIN = next(p for p in [Path('/kaggle/input/competitions/enveda-CASMI26-molecule-id-mass-spectra/train.parquet'),\n"
        "                         Path('/kaggle/input/enveda-CASMI26-molecule-id-mass-spectra/train.parquet')] if p.is_file())\n")

PREP = HEAD + f'HOLD = set({json.dumps(HOLD)})\n' + r'''subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit'], check=True)
import multiprocessing as mp
import numpy as np, pandas as pd, pyarrow.parquet as pq
(CODE / 'nrr_util.py').write_text(
    "from features import structure\n"
    "def st(s, nbits=" + str(CFG0['fp_bits']) + "):\n"
    "    try:\n        return s, structure(s, nbits)\n    except Exception:\n        return s, None\n")
import importlib; importlib.invalidate_caches(); import nrr_util
t0 = time.time()
_smi = pq.read_table(TRAIN, columns=['normalized_smiles']).column(0).unique().to_pylist()
with mp.Pool(os.cpu_count()) as _p:
    CACHE = dict(_p.imap_unordered(nrr_util.st, _smi, chunksize=256))
print('NRR structure cache', len(CACHE), 'smiles', sum(v is None for v in CACHE.values()), 'invalid', f'{time.time() - t0:.0f}s', flush=True)
import prepare
_orig = prepare.structure


def _cached(s, nbits=2048):
    v = CACHE[s] if s in CACHE else _orig(s, nbits)
    if v is None:
        raise ValueError('Invalid structure')
    return v


prepare.structure = _cached
cfg = dict(CFG0, work='/kaggle/working/cache', train_path=str(TRAIN))
report = prepare.prepare(cfg)
root = Path(cfg['work'])
_t = pq.read_table(TRAIN, columns=['inchikey14', 'normalized_smiles']).to_pandas().drop_duplicates()
_t = _t[_t.inchikey14.isin(HOLD)]
HKEYS = {CACHE[s][0] for s in _t.normalized_smiles if CACHE.get(s) is not None}
mol = pd.read_parquet(root / 'molecules.parquet'); spec = pd.read_parquet(root / 'spectra.parquet')
mol['split'] = np.where(mol.key.isin(HKEYS), 'validation', 'train')
spec['split'] = spec.key.map(dict(zip(mol.key, mol.split)))
mol.to_parquet(root / 'molecules.parquet', index=False); spec.to_parquet(root / 'spectra.parquet', index=False)
info = dict(holdout_ik14=len(HOLD), holdout_rows_ik14=int(_t.inchikey14.nunique()), holdout_keys=len(HKEYS),
            val_molecules=int(mol.split.eq('validation').sum()), val_spectra=int(spec.split.eq('validation').sum()),
            train_molecules=int(mol.split.eq('train').sum()), seconds=round(time.time() - t0))
(root / 'nrr_split.json').write_text(json.dumps(info, indent=2))
json.dump(sorted(HKEYS), open(root / 'holdout_keys.json', 'w'))
print('NRR_PREP_DONE', json.dumps(info), flush=True)
'''

TRAINK = HEAD + r'''import numpy as np, pandas as pd, torch
import train as T
WORK = next(p.parent for p in Path('/kaggle/input').rglob('nrr_split.json'))
print('NRR cache', WORK, (WORK / 'nrr_split.json').read_text(), flush=True)
data = T.Data(dict(CFG0, work=str(WORK)))
dev = torch.device('cuda')
VARIANTS = {'E16': dict(), 'ELONG': dict(epochs=200, patience=8)}
res = {}
for name, over in VARIANTS.items():
    cfg = dict(CFG0, work=str(WORK), **over)
    out = Path('/kaggle/working') / name; out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    r = T.train_stage(data, cfg, out, dev, deadline=time.monotonic() + 2.5 * 3600)
    r['seconds'] = round(time.time() - t0); res[name] = r
    (out / 'config.json').write_text(json.dumps(cfg, indent=2))
    print('NRR_VARIANT_DONE', name, json.dumps(r), flush=True)
(Path('/kaggle/working') / 'nrr_train_result.json').write_text(json.dumps(res, indent=2))
print('NRR_TRAIN_DONE', json.dumps(res), flush=True)
'''


def nb(cell):
    return dict(cells=[dict(cell_type='code', metadata={}, outputs=[], execution_count=None, source=cell.splitlines(keepends=True))],
                metadata=dict(kernelspec=dict(name='python3', display_name='Python 3', language='python')), nbformat=4, nbformat_minor=5)


def write(slug, cell, gpu, sources):
    compile(cell, slug, 'exec')
    out = HERE / 'kernels' / slug; out.mkdir(parents=True, exist_ok=True)
    (out / f'{slug}.ipynb').write_text(json.dumps(nb(cell), indent=1), encoding='utf-8')
    meta = dict(id=f'{OWNER}/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb', language='python', kernel_type='notebook',
                is_private=True, enable_gpu=gpu, enable_tpu=False, enable_internet=True, dataset_sources=[], kernel_sources=sources,
                competition_sources=['enveda-CASMI26-molecule-id-mass-spectra'], model_sources=[])
    if gpu:
        meta['machine_shape'] = 'NvidiaTeslaT4'
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print('built', out.relative_to(ROOT), meta['id'], 'gpu' if gpu else 'cpu')


write('enveda-exp002-nrr-prep', PREP, False, [])
write('enveda-exp002-nrr-train', TRAINK, True, [f'{OWNER}/enveda-exp002-nrr-prep'])

# nrr-refit (GPU; only after D-2026-10-25-04 passes): the chosen variant re-trained on ALL molecules (held-out panels
# included) for its best epoch count; final_model.pt + config.json. Build: python build.py refit <VARIANT> <EPOCHS>
REFIT = HEAD + r'''import numpy as np, pandas as pd, torch
import train as T
WORK = next(p.parent for p in Path('/kaggle/input').rglob('nrr_split.json'))
cfg = dict(CFG0, work=str(WORK), **__OVER__)
data = T.Data(cfg)
out = Path('/kaggle/working/refit'); out.mkdir(parents=True, exist_ok=True)
t0 = time.time()
r = T.train_stage(data, cfg, out, torch.device('cuda'), refit=True, epochs=__EPOCHS__, deadline=time.monotonic() + 3.0 * 3600)
r['seconds'] = round(time.time() - t0)
(out / 'config.json').write_text(json.dumps(cfg, indent=2))
for _n in ('features.py', 'model.py'):
    (out / _n).write_text(SRC[_n])
(out / 'refit_result.json').write_text(json.dumps(r, indent=2))
print('NRR_REFIT_DONE', json.dumps(r), flush=True)
'''
if len(sys.argv) > 1 and sys.argv[1] == 'refit':
    _v, _e = sys.argv[2], int(sys.argv[3])
    _over = {'E16': {}, 'ELONG': {'epochs': 200, 'patience': 8}}[_v]
    write(f'enveda-exp002-nrr-refit-{_v.lower()}', REFIT.replace('__OVER__', repr(_over)).replace('__EPOCHS__', str(_e)), True,
          [f'{OWNER}/enveda-exp002-nrr-prep'])
