"""D-2026-11-02-01: child-086 = child-085 + the second-neural-scorer layer of bgunshui/casmi26-480-neural-ensemble (public
0.480 = baidalinadilzhan's MIDX 0.479 notebook + this layer), copied unchanged: the final lists are scored by the public
Saner v1 bundle and by bgunshui/casmi26-scorer-train-public's retrained bundle (public kit, competition train.parquet only),
blended 0.5 z + 0.5 z per molecule; outside candidates are scored by the retrained bundle; plus its bundle-lookup fallback.
Each hunk is checked to apply to child-085's cell text exactly as it applies to the MIDX notebook's.
    python EXP/EXP002/kernels/build_c086.py   (tmp/pub_1101/midx and tmp/pub_1102/bg480 must hold the pulled notebooks)"""
import json, os, glob
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
src = lambda c: ''.join(c['source'])
def load(p): return json.load(open(p, encoding='utf-8'))
mid = load(glob.glob(R + '/tmp/pub_1101/midx/*.ipynb')[0]); bg = load(glob.glob(R + '/tmp/pub_1102/bg480/*.ipynb')[0])
c85 = load(R + '/EXP/EXP002/kernels/c085_m1_pcn15k_midx/enveda-exp002-c085-m1-pcn15k-midx.ipynb')
code = lambda nb: [c for c in nb['cells'] if c['cell_type'] == 'code']
M, B, C = code(mid), code(bg), code(c85)
assert len(M) == len(B) == len(C), (len(M), len(B), len(C))
changed = []
for i, (m, b, c) in enumerate(zip(M, B, C)):
    sm, sb, sc = src(m), src(b), src(c)
    if sm == sb:
        continue
    if sc == sm:                       # child-085 has the MIDX cell verbatim: take the 0.480 cell verbatim
        new = sb
    else:                              # apply the 0.480 hunk as a unique text replacement
        OLD = '    bundle = find_bundle(str(INPUT), ROOT, MODEL_PINS)\n'
        assert sm.count(OLD) == 1 and sc.count(OLD) == 1, f'cell {i}: unexpected hunk'
        new_part = sb[sb.index('    from pathlib import Path as _BPath'):sb.index('    bundle = _find_bundle_safe()\n') + len('    bundle = _find_bundle_safe()\n')]
        assert sm.replace(OLD, new_part) == sb, f'cell {i}: hunk is not the only difference'
        new = sc.replace(OLD, new_part)
    c['source'] = new.splitlines(keepends=True); c['outputs'] = []; c['execution_count'] = None
    changed.append(i)
print('changed code cells', changed)
assert len(changed) == 2
for c in c85['cells']:
    if c['cell_type'] == 'code':
        c['outputs'] = []; c['execution_count'] = None
OUT = R + '/EXP/EXP002/kernels/c086_m1_pcn15k_midx_nens'; slug = 'enveda-exp002-c086-m1-pcn15k-midx-nens'
json.dump(c85, open(f'{OUT}/{slug}.ipynb', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
meta = load(R + '/EXP/EXP002/kernels/c085_m1_pcn15k_midx/kernel-metadata.json')
meta.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb',
            kernel_sources=['bgunshui/casmi26-scorer-train-public'])
json.dump(meta, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
open(f'{OUT}/message.txt', 'w').write('exp002 child-086 = child-085 + bgunshui 480 neural-ensemble layer (final lists 0.5 z(public Saner v1) + '
    '0.5 z(bgunshui scorer-train-public retrain, competition train only); outsiders by the retrain), copied unchanged; '
    'public-tuned, post-hoc, Pick B clump parity; D-2026-11-02-01')
print('built', OUT)
