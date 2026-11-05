"""D-2026-11-06-05: child-093 = child-087 with bgunshui's v4 and v5 refits as scorer members 4 and 5. Final-list blend
0.5 z(public Saner v1) + 0.5 z(mean of z(bgunshui v2), z(own expA191), z(v4), z(v5)); outsiders as child-086 (v2 only).
Only cell 'BUNDLE = materialise_sources()' of child-087 changes. Each new member is staged with its own training config
as config.json (neural_scores.load_model builds the model from config.json and loads strictly) and with the kit files it
shipped (v5 ships its own features.py), else the public kit's.
    python EXP/EXP002/kernels/build_c093.py"""
import hashlib, json, os
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
SRC = R + '/EXP/EXP002/kernels/c087_m1_midx_nens3r'
SRC_SHA = 'd8c04b35a8b5ea55398995f4971c76f09ae7acf5923f7de79d544754f1e6420a'
TAG = 'c093-m1-midx-nens5'; slug = 'enveda-exp002-' + TAG; OUT = R + '/EXP/EXP002/kernels/' + TAG.replace('-', '_')
V4, V5 = 'bgunshui/casmi26-scorer-v4-model', 'bgunshui/casmi26-scorer-v5-model'
m = json.load(open(SRC + '/kernel-metadata.json'))
src_nb = f"{SRC}/{m['code_file']}"
assert hashlib.sha256(open(src_nb, 'rb').read()).hexdigest() == SRC_SHA, 'child-087 notebook changed'
assert 'bgunshui/casmi26-scorer-train-public' not in m.get('kernel_sources', []), 'dead kernel source still attached'
assert 'bgunshui/casmi26-scorer-v2-model' in m['dataset_sources'], 'slot 2 dataset missing'
nb = json.load(open(src_nb, encoding='utf-8'))
cells = [c for c in nb['cells'] if c['cell_type'] == 'code' and 'BUNDLE = materialise_sources()' in ''.join(c['source'])]
assert len(cells) == 1
c = cells[0]; s = ''.join(c['source'])
REP = [
 ("        if 'casmi-spectrum-model-v1' in str(_p) or 'kit_staged' in str(_p) or 'enveda-exp191-real2' in str(_p):\n",
  "        if 'casmi-spectrum-model-v1' in str(_p) or 'kit_staged' in str(_p) or 'enveda-exp191-real2' in str(_p) \\\n"
  "                or 'scorer-v4-model' in str(_p) or 'scorer-v5-model' in str(_p):\n"),
 ("print('SIM BUNDLE READY from', SIM_HITS[0].parent, flush=True)\n",
  "print('SIM BUNDLE READY from', SIM_HITS[0].parent, flush=True)\n"
  "def _stage_member(_tag, _out):\n"
  "    _hits = [p for p in _BP3('/kaggle/input').rglob('final_model.pt') if _tag in str(p)]\n"
  "    assert len(_hits) == 1, (_tag, _hits)\n"
  "    _src = _hits[0].parent; _dst = _P3('/kaggle/working') / _out; _dst.mkdir(parents=True, exist_ok=True)\n"
  "    for _n in ('model.py', 'features.py'):\n"
  "        _sh3.copy2(_src / _n if (_src / _n).is_file() else _P3(PUB_BUNDLE) / _n, _dst / _n)\n"
  "    _sh3.copy2(_src / 'config_used.json', _dst / 'config.json')\n"
  "    _sh3.copy2(_src / 'config_used.json', _dst / 'config_used.json')\n"
  "    _sh3.copy2(_hits[0], _dst / 'final_model.pt')\n"
  "    _cfg = _js3.loads((_dst / 'config.json').read_text())\n"
  "    print(_out.split('_')[0].upper(), 'BUNDLE READY from', _src, 'width', _cfg['width'], 'kit files',\n"
  "          [_n for _n in ('model.py', 'features.py') if (_src / _n).is_file()] or 'public', flush=True)\n"
  "    return str(_dst)\n"
  "V4_BUNDLE = _stage_member('scorer-v4-model', 'v4_bundle')\n"
  "V5_BUNDLE = _stage_member('scorer-v5-model', 'v5_bundle')\n"),
 ("_OK3 = score_final_lists()\nshutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_sim.parquet')\n"
  "if _OK2 and _OK3:\n",
  "_OK3 = score_final_lists()\nshutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_sim.parquet')\n"
  "BUNDLE = V4_BUNDLE\n_OK4 = score_final_lists()\nshutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_v4.parquet')\n"
  "BUNDLE = V5_BUNDLE\n_OK5 = score_final_lists()\nshutil.copyfile(ROOT / 'neural_candidate_features.parquet', ROOT / 'neural_v5.parquet')\n"
  "if _OK2 and _OK3 and _OK4 and _OK5:\n"),
 ("    _c = _pd.read_parquet(ROOT / 'neural_sim.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n",
  "    _c = _pd.read_parquet(ROOT / 'neural_sim.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n"
  "    _d = _pd.read_parquet(ROOT / 'neural_v4.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n"
  "    _e = _pd.read_parquet(ROOT / 'neural_v5.parquet').set_index(['molecule_id', 'smiles']).reindex(_a.index)\n"),
 ("    _a['neural_score'] = (_z(_a['neural_score'].fillna(0.0)) + _z(_b['neural_score'].fillna(0.0)) + _z(_c['neural_score'].fillna(0.0))) / 3\n"
  "    for _col in ('neural_cos', 'neural_fp', 'neural_std'):\n"
  "        _a[_col] = (_a[_col] + _b[_col].fillna(0.0) + _c[_col].fillna(0.0)) / 3\n"
  "    _a['neural_ok'] = _a['neural_ok'].astype(bool) & _b['neural_ok'].fillna(False).astype(bool) & _c['neural_ok'].fillna(False).astype(bool)\n",
  "    _M = (_b, _c, _d, _e)\n"
  "    _priv = sum(_z(_x['neural_score'].fillna(0.0)) for _x in _M) / len(_M)\n"
  "    _a['neural_score'] = 0.5 * _z(_a['neural_score'].fillna(0.0)) + 0.5 * _z(_priv)\n"
  "    for _col in ('neural_cos', 'neural_fp', 'neural_std'):\n"
  "        _a[_col] = 0.5 * _a[_col] + 0.5 * sum(_x[_col].fillna(0.0) for _x in _M) / len(_M)\n"
  "    for _x in _M:\n"
  "        _a['neural_ok'] = _a['neural_ok'].astype(bool) & _x['neural_ok'].fillna(False).astype(bool)\n"),
 ("    print('ENSEMBLE3 neural = (z(public) + z(bgunshui) + z(simscorer)) / 3', flush=True)\n"
  "else:\n    raise RuntimeError('ENSEMBLE3: a retrained scorer failed; refusing a silent two-model fallback')\n",
  "    print('ENSEMBLE5 neural = 0.5*z(public) + 0.5*z(mean z(bgunshui v2, own, v4, v5))', flush=True)\n"
  "else:\n    raise RuntimeError('ENSEMBLE5: a retrained scorer failed; refusing a silent fallback')\n"),
]
for a, b in REP:
    assert s.count(a) == 1, a[:70]; s = s.replace(a, b)
s = "import json as _js3\n" + s
c['source'] = s.splitlines(keepends=True)
for x in nb['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []; x['execution_count'] = None
os.makedirs(OUT, exist_ok=True)
json.dump(nb, open(f'{OUT}/{slug}.ipynb', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
m.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb',
         dataset_sources=m['dataset_sources'] + [V4, V5])
json.dump(m, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
open(f'{OUT}/message.txt', 'w').write(
    'exp002 child-093 = child-087 with bgunshui v4 + v5 refits as scorer members 4-5; final-list blend 0.5 z(public Saner v1) '
    '+ 0.5 z(mean z of bgunshui v2, own expA191, v4, v5); outsiders as child-086; D-2026-11-06-05')
compile(s, 'cell', 'exec')
print('built', OUT, hashlib.sha256(open(f'{OUT}/{slug}.ipynb', 'rb').read()).hexdigest())
