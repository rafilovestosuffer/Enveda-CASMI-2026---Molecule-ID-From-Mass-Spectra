"""child-138 = the public ishankarnick 0.512 notebook (v1, unchanged) + child-116's g2m cell appended after its tier cell (D-2026-11-30-02).

The 0.512 notebook = junlaii casmi26-v35-kmax1 (via alexchilton's public copy) + ishankarnick's virtual tier with kmax 1, a third
scorer (v80, w 0.15) and parent-spectrum evidence in the tier order. child-116 = the 0.509 notebook + g2m (top 1 new MERGED
generated candidate inserted from rank 3; public 0.509 -> 0.513). The g2m cell reads only ROOT / NB_T0 / IS_RERUN / PIPELINE_DONE
through globals().get (defined identically in both notebooks) and the submission.csv the tier cell leaves; it fails closed
(keeps the list) on any error or when less than its time guard is left before 8.6 h.

Changes to the 0.512 notebook (pinned by sha256), nothing else:
  1. + one code cell at the end = child-116's g2m cell (child-116 notebook sha256 d8b6b55e..., cell 24, byte-identical)
  2. metadata: + dataset deepernet/casmi26-c3gen, + kernel source rafiurrahman01/enveda-exp223-gen100m-index (the generated-
     structure index, a private output of account 1, so this child runs on account 1); new slug / title; message
usage: python build_c138_ps512g2m.py [--slug enveda-exp002-c138-ps512-genmf-rank3]
"""
import argparse
import copy
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
PS_NB = HERE / 'ps512_src' / 'casmi26-lb-0-512-parent-spectrum-evidence.ipynb'
PS_META = HERE / 'ps512_src' / 'kernel-metadata.json'
PS_SHA = '3d2bac049f8087705f44f307518954173e4e9498fdd81a59b73518878f6eed2b'
C116 = HERE / 'enveda-exp002-v509-genmf-rank3'
C116_SHA = 'd8b6b55e62f9afcde58cb1002265a98a0134a4acc78a076e39a9567037e86e7b'
G2M_HEAD = '# ---- GEN-S G2M (expA225 PASS branch)'
TIER_HEAD = '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====='

ap = argparse.ArgumentParser()
ap.add_argument('--slug', default='enveda-exp002-c138-ps512-genmf-rank3')
args = ap.parse_args()

raw = PS_NB.read_bytes()
assert hashlib.sha256(raw).hexdigest() == PS_SHA, 'pinned 0.512 notebook changed'
nb = json.loads(raw.decode('utf-8'))
raw116 = (C116 / f'{C116.name}.ipynb').read_bytes()
assert hashlib.sha256(raw116).hexdigest() == C116_SHA, 'child-116 notebook changed'
nb116 = json.loads(raw116.decode('utf-8'))

g = [c for c in nb116['cells'] if c['cell_type'] == 'code' and ''.join(c['source']).startswith(G2M_HEAD)]
assert len(g) == 1
g2m = copy.deepcopy(g[0])
g2m['outputs'] = []
g2m['execution_count'] = None
assert not any(''.join(c['source']).startswith(G2M_HEAD) for c in nb['cells'])
last = nb['cells'][-1]
assert last['cell_type'] == 'code' and ''.join(last['source']).startswith(TIER_HEAD), 'the tier cell is not the last cell'
n0 = len(nb['cells'])
nb['cells'].append(g2m)
compile(''.join(g2m['source']), 'g2m', 'exec')
nb0 = json.loads(raw.decode('utf-8'))
assert nb['cells'][:n0] == nb0['cells'] and len(nb['cells']) == n0 + 1

DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
txt = json.dumps(nb, ensure_ascii=False, indent=1)
assert '\r' not in ''.join(''.join(c['source']) for c in nb['cells'])
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads(PS_META.read_text(encoding='utf-8'))
for k in ('id_no',):
    meta.pop(k, None)
meta['id'] = f'rafiurrahman01/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
meta['is_private'] = True
meta['keywords'] = ['gpu']
assert meta['enable_gpu'] is True and meta['enable_internet'] is False and meta['machine_shape'] == 'NvidiaTeslaT4'
m116 = json.loads((C116 / 'kernel-metadata.json').read_text(encoding='utf-8'))
assert meta['docker_image'] == m116['docker_image']
meta['dataset_sources'] = sorted(set(meta['dataset_sources']) | {'deepernet/casmi26-c3gen'})
meta['kernel_sources'] = sorted(set(meta['kernel_sources']) | {'rafiurrahman01/enveda-exp223-gen100m-index'})
assert set(m116['dataset_sources']) - set(meta['dataset_sources']) == set(), set(m116['dataset_sources']) - set(meta['dataset_sources'])
assert set(m116['kernel_sources']) <= set(meta['kernel_sources'])
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg116 = (C116 / 'message.txt').read_text(encoding='utf-8').strip()
tail = msg116.split(' + top 1 new MERGED', 1)[1]
msg = ('exp002 child-138 = public ishankarnick 0.512 notebook (junlaii v35 kmax 1 + third tier scorer + parent-spectrum evidence) unchanged '
       '+ child-116\'s g2m cell: top 1 new MERGED' + tail + ' (D-2026-11-30-02)')
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; sha256', hashlib.sha256((DST / f'{args.slug}.ipynb').read_bytes()).hexdigest())
print('message:', msg)
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
