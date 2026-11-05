"""D-2026-11-02-05: child-088 = child-086 with a three-model final-list blend: z(public Saner v1), z(bgunshui's retrain),
z(our expA189 SIM-SCORER), weight 1/3 each (child-086: 1/2 + 1/2 of the first two). Outside candidates stay scored by
bgunshui's retrain, exactly as in child-086. Only cell 'BUNDLE = materialise_sources()' changes: _swap_to_ours() still
returns bgunshui's bundle (its search now skips our dataset's path), and a third bundle is read from
rafiurrahman01/enveda-exp189-simscorer.
    python EXP/EXP002/kernels/build_c088.py"""
import json, os, sys
DS = sys.argv[1] if len(sys.argv) > 1 else 'enveda-exp189-simscorer'      # third member's dataset (rafiurrahman01/DS)
TAG = sys.argv[2] if len(sys.argv) > 2 else 'c088-m1-midx-nens3'
CH = TAG.split('-')[0]
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = R + '/EXP/EXP002/kernels/' + (sys.argv[3] if len(sys.argv) > 3 else 'c086_m1_pcn15k_midx_nens')   # base child dir
OUT = R + '/EXP/EXP002/kernels/' + TAG.replace('-', '_')
s86 = json.load(open(SRC + '/kernel-metadata.json'))['code_file'][:-6]; slug = 'enveda-exp002-' + TAG
nb = json.load(open(f'{SRC}/{s86}.ipynb', encoding='utf-8'))
cells = [c for c in nb['cells'] if c['cell_type'] == 'code' and ''.join(c['source']).startswith('BUNDLE = materialise_sources()')]
assert len(cells) == 1
c = cells[0]; s = ''.join(c['source'])
REP = [
 ("        if 'casmi-spectrum-model-v1' in str(_p) or 'kit_staged' in str(_p):\n",
  "        if 'casmi-spectrum-model-v1' in str(_p) or 'kit_staged' in str(_p) or '" + DS + "' in str(_p):\n"),
 ("BUNDLE = OURS_BUNDLE\nPIPELINE_DONE",
  "SIM_HITS = [p for p in _BP3('/kaggle/input').rglob('final_model.pt') if '" + DS + "' in str(p)]\n"
  "assert len(SIM_HITS) == 1, SIM_HITS\n"
  "SIM_BUNDLE = _P3('/kaggle/working/sim_bundle'); SIM_BUNDLE.mkdir(parents=True, exist_ok=True)\n"
  "for _n in ('model.py', 'features.py', 'config.json'):\n"
  "    _sh3.copy2(_P3(PUB_BUNDLE) / _n, SIM_BUNDLE / _n)\n"
  "_sh3.copy2(SIM_HITS[0].parent / 'config_used.json', SIM_BUNDLE / 'config_used.json')\n"
  "_sh3.copy2(SIM_HITS[0], SIM_BUNDLE / 'final_model.pt')\n"
  "SIM_BUNDLE = str(SIM_BUNDLE)\n"
  "print('SIM BUNDLE READY from', SIM_HITS[0].parent, flush=True)\n"
  "assert OURS_BUNDLE != PUB_BUNDLE, 'bgunshui retrain not found'\n"
  "BUNDLE = OURS_BUNDLE\nPIPELINE_DONE"),
 ("if score_final_lists():\n    shutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_ours.parquet')\n",
  "_OK2 = score_final_lists()\nshutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_ours.parquet')\n"
  "BUNDLE = SIM_BUNDLE\n_OK3 = score_final_lists()\nshutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_sim.parquet')\n"
  "if _OK2 and _OK3:\n"),
 ("    _b = _pd.read_parquet(ROOT / 'neural_ours.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n",
  "    _b = _pd.read_parquet(ROOT / 'neural_ours.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n"
  "    _c = _pd.read_parquet(ROOT / 'neural_sim.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n"),
 ("    _a['neural_score'] = 0.5 * _z(_a['neural_score'].fillna(0.0)) + 0.5 * _z(_b['neural_score'].fillna(0.0))\n"
  "    _a['neural_cos'] = 0.5 * _a['neural_cos'] + 0.5 * _b['neural_cos'].fillna(0.0)\n"
  "    _a['neural_fp'] = 0.5 * _a['neural_fp'] + 0.5 * _b['neural_fp'].fillna(0.0)\n"
  "    _a['neural_std'] = 0.5 * _a['neural_std'] + 0.5 * _b['neural_std'].fillna(0.0)\n"
  "    _a['neural_ok'] = _a['neural_ok'].astype(bool) & _b['neural_ok'].fillna(False).astype(bool)\n",
  "    _a['neural_score'] = (_z(_a['neural_score'].fillna(0.0)) + _z(_b['neural_score'].fillna(0.0)) + _z(_c['neural_score'].fillna(0.0))) / 3\n"
  "    for _col in ('neural_cos', 'neural_fp', 'neural_std'):\n"
  "        _a[_col] = (_a[_col] + _b[_col].fillna(0.0) + _c[_col].fillna(0.0)) / 3\n"
  "    _a['neural_ok'] = _a['neural_ok'].astype(bool) & _b['neural_ok'].fillna(False).astype(bool) & _c['neural_ok'].fillna(False).astype(bool)\n"),
 ("    print('ENSEMBLE neural = 0.5*z(public) + 0.5*z(ours)', flush=True)\n",
  "    print('ENSEMBLE3 neural = (z(public) + z(bgunshui) + z(simscorer)) / 3', flush=True)\n"
  "else:\n    raise RuntimeError('ENSEMBLE3: a retrained scorer failed; refusing a silent two-model fallback')\n"),
]
for a, b in REP:
    assert s.count(a) == 1, a[:70]; s = s.replace(a, b)
s = "import shutil as _sh3\nfrom pathlib import Path as _P3, Path as _BP3\n" + s
c['source'] = s.splitlines(keepends=True)
for x in nb['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []; x['execution_count'] = None
os.makedirs(OUT, exist_ok=True)
json.dump(nb, open(f'{OUT}/{slug}.ipynb', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
m = json.load(open(f'{SRC}/kernel-metadata.json'))
m.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb',
         dataset_sources=m['dataset_sources'] + ['rafiurrahman01/' + DS])
# bgunshui's kernel output can no longer be attached (5 Nov); the same retrain is published as a dataset (D-2026-11-06-03)
KS_DEAD, DS_SLOT2 = 'bgunshui/casmi26-scorer-train-public', 'bgunshui/casmi26-scorer-v2-model'
if KS_DEAD in m.get('kernel_sources', []):
    m['kernel_sources'] = [k for k in m['kernel_sources'] if k != KS_DEAD]
    m['dataset_sources'] = m['dataset_sources'] + [DS_SLOT2]
json.dump(m, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
open(f'{OUT}/message.txt', 'w').write(f'exp002 child-{CH[1:]} = child-086 with a three-model final-list neural blend (z public Saner v1 + '
    f'z bgunshui retrain + z own retrain from {DS}, 1/3 each); outsiders as child-086; D-2026-11-02-05/-09'
    + ('; bgunshui retrain attached as dataset bgunshui/casmi26-scorer-v2-model (D-2026-11-06-03)' if DS_SLOT2 in m['dataset_sources'] else ''))
compile(s, 'cell', 'exec'); print('built', OUT)
