"""child-123 = child-119 with our tier prior v2 (route features, D-2026-11-27-11) instead of v1.

child-119 (public 0.507) = child-116 with our own tier prior v1 (vt_lp_own.npy from rafiurrahman01/g-enveda-vtlp-vtlp-train-1125-2025-s0)
quantile-mapped onto the published prior's marginal (335 knots). child-123 changes exactly two things:
  1. kernel_sources: the v1 stage-B kernel -> the v2 stage-B2 kernel (EXP/EXP002/vtlp/vtlp_train2.py; same output name vt_lp_own.npy)
  2. VT_CFG 'LP_QMAP' knots -> the knots of the v2 prior (EXP/EXP002/vtlp/vtlp_qmap.py run on the v2 output)
Everything else (code cells, other inputs, c1 1.5, g2m insert) is byte-identical to child-119 (pinned by sha256 below).
usage: python build_c123_ownlp2.py --qmap PATH/qmap.json --lp-kernel rafiurrahman01/<stage B2 kernel> [--slug enveda-exp002-c123-ownlp2]
"""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-c119-ownq'
SRC_SHA = '76ba473e8b25eda73be494532759d8eb8b52b245ebd2fe389fe963c6311b8859'
OLD_LP_KERNEL = 'rafiurrahman01/g-enveda-vtlp-vtlp-train-1125-2025-s0'

ap = argparse.ArgumentParser()
ap.add_argument('--qmap', required=True)
ap.add_argument('--lp-kernel', required=True)
ap.add_argument('--slug', default='enveda-exp002-c123-ownlp2')
args = ap.parse_args()
assert args.lp_kernel.startswith('rafiurrahman01/') and args.lp_kernel != OLD_LP_KERNEL

Q = json.load(open(args.qmap, encoding='utf-8'))
xk, yk = [round(float(v), 4) for v in Q['x']], [round(float(v), 4) for v in Q['y']]
assert len(xk) == len(yk) >= 50
assert all(b > a for a, b in zip(xk, xk[1:])) and all(b >= a for a, b in zip(yk, yk[1:]))

raw = (SRC / f'{SRC.name}.ipynb').read_bytes()
sha = hashlib.sha256(raw).hexdigest()
assert sha == SRC_SHA, ('child-119 notebook changed', sha)
nb = json.loads(raw.decode('utf-8'))

PAT = re.compile(r"'LP_QMAP': \[\[[^\]]*\], \[[^\]]*\]\]\}")
NEW_CFG = "'LP_QMAP': [" + repr(xk) + ", " + repr(yk) + "]}"
hits = 0
for c in nb['cells']:
    if c['cell_type'] != 'code':
        continue
    s0 = ''.join(c['source']) if isinstance(c['source'], list) else c['source']
    if "'LP_QMAP': [[" not in s0:
        continue
    assert len(PAT.findall(s0)) == 1, 'LP_QMAP literal not found exactly once'
    s = PAT.sub(lambda m: NEW_CFG, s0)
    compile(s, 'vt_cell', 'exec')
    c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
    hits += 1
assert hits == 1, hits
txt = json.dumps(nb, ensure_ascii=False, indent=1)
assert 'vt_lp_e1' not in txt and NEW_CFG in txt

DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
assert OLD_LP_KERNEL in meta['kernel_sources']
meta['kernel_sources'] = [args.lp_kernel if k == OLD_LP_KERNEL else k for k in meta['kernel_sources']]
meta['id'] = f'rafiurrahman01/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
assert 'ishankarnick/casmi26-vtlp' not in meta['dataset_sources']
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
old = 'exp002 child-119 = child-116 with our own virtual-tier prior (vt_lp_own, public code EXP/EXP002/vtlp; quantile-mapped onto the tier prior scale, 335 knots)'
assert msg.startswith(old), msg[:300]
new = ('exp002 child-123 = child-119 with our tier prior v2 (route features of the parents, leave-one-out; public code '
       f'EXP/EXP002/vtlp/vtlp_route_shard.py + vtlp_train2.py; quantile-mapped, {len(xk)} knots); child-119 = child-116 with '
       'our own virtual-tier prior v1 instead of casmi26-vtlp')
msg = new + msg[len(old):].replace(' instead of casmi26-vtlp', '', 1)
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; kernel_sources', meta['kernel_sources'])
print('message:', msg[:400])
assert size < 1_040_000, 'notebook over the push limit'
