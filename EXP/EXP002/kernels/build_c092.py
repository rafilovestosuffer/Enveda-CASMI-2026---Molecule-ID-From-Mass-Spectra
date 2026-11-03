"""D-2026-11-03-07: child-092 = child-087 with slot 3 = z(mean of per-member z-scores) over every member bundle in
rafiurrahman01/<DS> (expA191's member plus the expA194 members that passed the guard), stored flat at the dataset root
as final_model_<seed>.pt plus one config_used.json (`datasets create -r skip` drops sub-folders). Blend weights unchanged: (z public v1 + z bgunshui + z slot 3) / 3. Outsiders as
child-087. Only child-087's 'BUNDLE = materialise_sources()' cell changes.
    python EXP/EXP002/kernels/build_c092.py enveda-exp194-members <n_members>"""
import json, os, sys
DS = sys.argv[1]; NM = int(sys.argv[2])
TAG = 'c092-m1-midx-nens3r-mem'
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = R + '/EXP/EXP002/kernels/c087_m1_midx_nens3r'; OUT = R + '/EXP/EXP002/kernels/' + TAG.replace('-', '_')
m87 = json.load(open(SRC + '/kernel-metadata.json')); slug = 'enveda-exp002-' + TAG
nb = json.load(open(f"{SRC}/{m87['code_file']}", encoding='utf-8'))
cells = [c for c in nb['cells'] if c['cell_type'] == 'code' and 'SIM_HITS = ' in ''.join(c['source'])]
assert len(cells) == 1
c = cells[0]; s = ''.join(c['source'])
OLD_DS = 'enveda-exp191-real2'
REP = [
 ("'casmi-spectrum-model-v1' in str(_p) or 'kit_staged' in str(_p) or '" + OLD_DS + "' in str(_p)",
  "'casmi-spectrum-model-v1' in str(_p) or 'kit_staged' in str(_p) or '" + DS + "' in str(_p)"),
 ("SIM_HITS = [p for p in _BP3('/kaggle/input').rglob('final_model.pt') if '" + OLD_DS + "' in str(p)]\n"
  "assert len(SIM_HITS) == 1, SIM_HITS\n"
  "SIM_BUNDLE = _P3('/kaggle/working/sim_bundle'); SIM_BUNDLE.mkdir(parents=True, exist_ok=True)\n"
  "for _n in ('model.py', 'features.py', 'config.json'):\n"
  "    _sh3.copy2(_P3(PUB_BUNDLE) / _n, SIM_BUNDLE / _n)\n"
  "_sh3.copy2(SIM_HITS[0].parent / 'config_used.json', SIM_BUNDLE / 'config_used.json')\n"
  "_sh3.copy2(SIM_HITS[0], SIM_BUNDLE / 'final_model.pt')\n"
  "SIM_BUNDLE = str(SIM_BUNDLE)\n"
  "print('SIM BUNDLE READY from', SIM_HITS[0].parent, flush=True)\n",
  "SIM_HITS = sorted(p for p in _BP3('/kaggle/input').rglob('final_model_*.pt') if '" + DS + "' in str(p))\n"
  "assert len(SIM_HITS) == " + str(NM) + ", SIM_HITS\n"
  "SIM_BUNDLES = []\n"
  "for _k, _h in enumerate(SIM_HITS):\n"
  "    _d = _P3(f'/kaggle/working/sim_bundle_{_k}'); _d.mkdir(parents=True, exist_ok=True)\n"
  "    for _n in ('model.py', 'features.py', 'config.json'):\n"
  "        _sh3.copy2(_P3(PUB_BUNDLE) / _n, _d / _n)\n"
  "    _sh3.copy2(_h.parent / 'config_used.json', _d / 'config_used.json'); _sh3.copy2(_h, _d / 'final_model.pt')\n"
  "    SIM_BUNDLES.append(str(_d))\n"
  "print('SIM BUNDLE READY', len(SIM_BUNDLES), 'members from', [str(_h.parent) for _h in SIM_HITS], flush=True)\n"),
 ("BUNDLE = SIM_BUNDLE\n_OK3 = score_final_lists()\nshutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_sim.parquet')\n",
  "_OK3 = True\n"
  "for _k, _bd in enumerate(SIM_BUNDLES):\n"
  "    BUNDLE = _bd\n"
  "    _OK3 = score_final_lists() and _OK3\n"
  "    shutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / f'neural_sim_{_k}.parquet')\n"),
 ("    _c = _pd.read_parquet(ROOT / 'neural_sim.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n",
  "    _cs = [_pd.read_parquet(ROOT / f'neural_sim_{_k}.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index) for _k in range(len(SIM_BUNDLES))]\n"),
 ("    _a['neural_score'] = (_z(_a['neural_score'].fillna(0.0)) + _z(_b['neural_score'].fillna(0.0)) + _z(_c['neural_score'].fillna(0.0))) / 3\n",
  "    _c = _cs[0].copy()\n"
  "    _c['neural_score'] = sum(_z(_x['neural_score'].fillna(0.0)) for _x in _cs) / len(_cs)\n"
  "    for _col in ('neural_cos', 'neural_fp', 'neural_std'):\n"
  "        _c[_col] = sum(_x[_col].fillna(0.0) for _x in _cs) / len(_cs)\n"
  "    _c['neural_ok'] = _cs[0]['neural_ok'].fillna(False).astype(bool)\n"
  "    for _x in _cs[1:]:\n"
  "        _c['neural_ok'] = _c['neural_ok'] & _x['neural_ok'].fillna(False).astype(bool)\n"
  "    _a['neural_score'] = (_z(_a['neural_score'].fillna(0.0)) + _z(_b['neural_score'].fillna(0.0)) + _z(_c['neural_score'].fillna(0.0))) / 3\n"),
 ("    print('ENSEMBLE3 neural = (z(public) + z(bgunshui) + z(simscorer)) / 3', flush=True)\n",
  "    print('ENSEMBLE3 neural = (z(public) + z(bgunshui) + z(mean of', len(SIM_BUNDLES), 'member z)) / 3', flush=True)\n"),
]
for a, b in REP:
    assert s.count(a) == 1, a[:90]; s = s.replace(a, b)
assert '_z(' in s and 'def _z' in ''.join(''.join(x['source']) for x in nb['cells'] if x['cell_type'] == 'code')
c['source'] = s.splitlines(keepends=True)
for x in nb['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []; x['execution_count'] = None
os.makedirs(OUT, exist_ok=True)
json.dump(nb, open(f'{OUT}/{slug}.ipynb', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
m = dict(m87)
m.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb',
         dataset_sources=[d for d in m87['dataset_sources'] if d != 'rafiurrahman01/' + OLD_DS] + ['rafiurrahman01/' + DS])
json.dump(m, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
open(f'{OUT}/message.txt', 'w').write(f'exp002 child-092 = child-087 with slot 3 = z-mean of {NM} own real-data scorer members '
    f'(expA191 + expA194 seeds that passed the guard, {DS}); blend (z public v1 + z bgunshui + z slot 3) / 3; D-2026-11-03-07')
compile(s, 'cell', 'exec'); print('built', OUT)
