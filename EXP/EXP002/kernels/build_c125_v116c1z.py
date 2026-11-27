"""child-125 = child-116 with the virtual tier's rank-1 margin c1 1.5 -> 0.0 (D-2026-11-27-13, branch (b) only).

Built only when the p125 probes read T_hi >= 1 and p125-c1z - 0.509 >= +0.004: the tier's top-1 new candidate then takes
rank 1 where its score s = z(f.z) + 0.25 * prior beats the pipeline leader's z(f.z) (c1 0). Inserts at ranks 2+ (c 1.0),
kmax 10, the ranks 3-10 fill, the stratum, the prior and the g2m rank-3 insert are unchanged.
Changes to child-116 (EXP/EXP002/kernels/enveda-exp002-v509-genmf-rank3, pinned by sha256): the VT_RULE literal in the VT
cell; slug / title / message. Nothing else.
usage: python build_c125_v116c1z.py [--slug enveda-exp002-c125-v116c1z]
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-v509-genmf-rank3'
SRC_SHA = 'd8b6b55e62f9afcde58cb1002265a98a0134a4acc78a076e39a9567037e86e7b'
OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
NEW = ("VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 0.0, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
       "   # child-125: c1 1.5 -> 0.0 (D-2026-11-27-13)")

ap = argparse.ArgumentParser()
ap.add_argument('--slug', default='enveda-exp002-c125-v116c1z')
args = ap.parse_args()

raw = (SRC / f'{SRC.name}.ipynb').read_bytes()
sha = hashlib.sha256(raw).hexdigest()
assert sha == SRC_SHA, f'child-116 notebook changed: {sha}'
nb = json.loads(raw.decode('utf-8'))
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

DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.pop('id_no', None)
meta['id'] = f'rafiurrahman01/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
assert msg.startswith('exp002 child-116 = '), msg[:80]
msg = msg.replace('exp002 child-116 = ', "exp002 child-125 = child-116 with the virtual tier's rank-1 margin c1 1.5 -> 0.0 "
                  '(D-2026-11-27-13); child-116 = ', 1)
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('child-116 sha256', sha[:16], '| written', DST.name, size, 'bytes; message:', msg[:160])
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
