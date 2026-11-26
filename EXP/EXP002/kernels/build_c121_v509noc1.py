"""child-121 = the public ishankarnick 0.509 notebook (pinned, src_ishankarnick_0509_1124) with the tier's rank-1
replacement off (VT_RULE c1 1.5 -> 1e9), on team account rhrhrhrhrh (D-2026-11-26-04).

Twin of child-120 on the published prior: child-120 - child-119 measures c1 off with our quantile-mapped prior,
child-121 - 0.509 (the notebook's public score, also 0.509 on other teams' accounts) measures it with vt_lp_e1. The notebook
reads no account-1 output, so it runs on rhrh's GPU. Measurement only (vtlp has no generating code); not a final pick.
usage: python build_c121_v509noc1.py
"""
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'src_ishankarnick_0509_1124'
SLUG = 'enveda-exp002-c121-v509noc1'
DST = HERE / f'rhrh-{SLUG}'

nbf = next(SRC.glob('*.ipynb'))
raw = nbf.read_bytes()
print('0.509 source sha256', hashlib.sha256(raw).hexdigest())
nb = json.loads(raw.decode('utf-8'))
OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
NEW = ("VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1e9, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
       "   # child-121: c1 1.5 -> 1e9, the tier never replaces rank 1")
hits = 0
for c in nb['cells']:
    if c['cell_type'] != 'code':
        continue
    s0 = ''.join(c['source']) if isinstance(c['source'], list) else c['source']
    if OLD not in s0:
        continue
    assert s0.count(OLD) == 1
    s = s0.replace(OLD, NEW)
    compile(s, 'vt_cell', 'exec')
    c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
    hits += 1
assert hits == 1, hits
txt = json.dumps(nb, ensure_ascii=False, indent=1)
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{SLUG}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.pop('id_no', None)
meta['id'] = f'rhrhrhrhrh/{SLUG}'
meta['title'] = SLUG.replace('-', ' ')
meta['code_file'] = f'{SLUG}.ipynb'
meta['is_private'] = True
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = ('exp002 child-121 = public ishankarnick/casmi26-lb-0-509-47-7m-virtual-natural-products unchanged except VT_RULE c1 '
       '1.5 -> off (the virtual tier never replaces rank 1; ranks 2+ and fill unchanged); twin of child-120 on the published '
       'prior (D-2026-11-26-04). Measurement, not a final pick.')
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{SLUG}.ipynb').stat().st_size
print('written', DST, size, 'bytes')
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
