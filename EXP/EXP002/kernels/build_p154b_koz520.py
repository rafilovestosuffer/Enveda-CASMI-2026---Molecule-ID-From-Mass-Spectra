"""Probe P154B (D-2026-12-03-03): public notebook kozykappa/casmi26-0-517-nlc-overlay-ice-gl (team 0.520 on the official
LB 3 Dec 00:05 UTC; = josepedrosolano V66AG 0.517 + formula-consensus overlay + ICE/GL guarded fusion) with code cells
unchanged, run on our account. Calibration probe for the V66AG line; NEVER a final pick (its analog_ranker3.txt LightGBM
weights have no public training code: host rule D-2026-10-18-01(a)). Pinned by sha256 in koz520_src/.
usage: python build_p154b_koz520.py
"""
import copy, hashlib, json, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
SRC = HERE / 'koz520_src'
NB = next(SRC.glob('*.ipynb'))
SHA = 'f7c0e515faacfb75'
LIMIT = 1_048_576
raw = NB.read_bytes()
assert hashlib.sha256(raw).hexdigest().startswith(SHA), 'pinned base notebook changed'
nb0 = json.loads(raw.decode('utf-8'))
code0 = [c for c in nb0['cells'] if c['cell_type'] == 'code']
slug = 'enveda-exp002-p154b-koz520'
nb = copy.deepcopy(nb0)
credit = (f'{slug}: built by EXP/EXP002/kernels/build_p154b_koz520.py (D-2026-12-03-03) from the public notebook '
          'kozykappa/casmi26-0-517-nlc-overlay-ice-gl (sha256 f7c0e515faacfb75), code cells unchanged. Credit: kozykappa, '
          'josepedrosolano (V66AG), dennis6886, adityaraj0612 (ICE+GL), shalukumari456 (overlay / exp375) and the authors they '
          'credit. Calibration probe, never a final pick.')
nb['cells'] = [dict(cell_type='markdown', metadata={}, source=[credit])] + copy.deepcopy(code0)
for k in ('casmi', 'papermill', 'kaggle'):
    nb['metadata'].pop(k, None)
assert [c for c in nb['cells'] if c['cell_type'] == 'code'] == code0
dst = HERE / slug
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir()
(dst / f'{slug}.ipynb').write_bytes((json.dumps(nb, ensure_ascii=False, indent=1) + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.pop('id_no', None)
meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb', is_private=True, keywords=['gpu'])
assert meta['enable_gpu'] is True and meta['enable_internet'] is False and meta['machine_shape'] == 'NvidiaTeslaT4'
(dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = ('exp002 probe P154B = public kozykappa casmi26-0-517-nlc-overlay-ice-gl (V66AG 0.517 + overlay + ICE/GL; team 0.520) '
       'unchanged; calibration probe for the V66AG line, never a final pick (D-2026-12-03-03)')
(dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
n = json.loads(json.dumps(nb))
for x in n['cells']:
    if x['cell_type'] == 'code':
        x['outputs'] = []
    if isinstance(x.get('source'), list):
        x['source'] = ''.join(x['source'])
cli = len(json.dumps(n))
b = (dst / f'{slug}.ipynb').read_bytes()
print(slug, 'CLI json', cli, 'headroom', LIMIT - cli, 'sha256', hashlib.sha256(b).hexdigest())
assert cli < LIMIT
