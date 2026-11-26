"""child-120 = child-119 with the virtual tier's rank-1 replacement switched off (D-2026-11-26-02).

The tier inserts a structure in front of the pipeline's rank 1 iff its score s = z(f.z) + 0.25 * prior beats the leader's
z(f.z) + c1 (c1 1.5). Every overlay on this stack that was allowed to change rank 1 lost on the public board (APRIOR-G
0.459 vs 0.498, ICESWAP -0.035, PubChem-lead lock -0.086, child-118's affine-prior tier 0.445 vs 0.513). child-120 sets
c1 = 1e9: rank 1 always stays the pipeline's; inserts at ranks 2+ (margin c 1.0), kmax and the ranks 3-10 fill are unchanged.
Paired with child-119 it measures the net of the tier's rank-1 inserts, and it removes the prior-tail failure mode at rank 1.

Changes to child-119 (VT_RULE literal in the VT cell; slug / title / message), nothing else.
usage: python build_c120_noc1.py [--slug enveda-exp002-c120-noc1]
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-c119-ownq'

ap = argparse.ArgumentParser()
ap.add_argument('--slug', default='enveda-exp002-c120-noc1')
args = ap.parse_args()

raw = (SRC / f'{SRC.name}.ipynb').read_bytes()
print('child-119 notebook sha256', hashlib.sha256(raw).hexdigest())
nb = json.loads(raw.decode('utf-8'))
OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
NEW = ("VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1e9, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
       "   # child-120: c1 1.5 -> 1e9, the tier never replaces rank 1")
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
meta['id'] = f'rafiurrahman01/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
assert msg.startswith('exp002 child-119 = '), msg[:80]
msg = msg.replace('exp002 child-119 = ', 'exp002 child-120 = child-119 with the virtual tier never replacing rank 1 (c1 1.5 -> off; ranks 2+ and fill unchanged); child-119 = ', 1)
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; message:', msg[:200])
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
