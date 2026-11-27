"""Weak-group tier fill (prepared 28 Nov 2026 for the D-2026-11-28-00 (5) pass branch; NOT pre-registered as a child yet).

A second virtual-tier pass, inserted right after the notebook's tier cell (before the g2m cell), that touches ONLY the weak
group (VT_RULE strat 'restpos': library match < 0.825, no ExtLib change, positive spectra only). There the published tier is
off and the pipeline's ranks 2-25 hold ~0 (ishankarnick's reversal probe on the 0.500 stack: 0.127 -> 0.006), so the pass
puts the tier's first N new candidates at ranks 2..N+1 ('pos' rule) and leaves rank 1 alone. The tier settings are probe
p126c's (K 300 survivors, the first 300 re-ordered by the two neural scorers at weights 0.5 / 1.5).

The copy reuses the tier cell's global _VT_FILES (the embedded code, ~1 MB of the notebook is not duplicated) and writes
its own vt_lists_weak.json / submission_before_vt_weak.csv. In the scoring rerun a failure keeps the submission as the
first tier cell left it (no LOUD).
usage: python build_c128_weakfill.py --src DIR --owner rafiurrahman01 --slug SLUG --child 128 [--n 12] [--w2 0.5 --wx 1.5]
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--src', default='enveda-exp002-v509-genmf-rank3')
ap.add_argument('--owner', default='rafiurrahman01')
ap.add_argument('--slug', default='enveda-exp002-c128-genmf-weakfill')
ap.add_argument('--child', default='128')
ap.add_argument('--n', type=int, default=12)
ap.add_argument('--w2', type=float, default=0.5)
ap.add_argument('--wx', type=float, default=1.5)
ap.add_argument('--K', type=int, default=300)
args = ap.parse_args()
SRC = HERE / args.src
DST = HERE / (f'rhrh-{args.slug}' if args.owner == 'rhrhrhrhrh' else args.slug)

nbf = next(SRC.glob('*.ipynb'))
raw = nbf.read_bytes()
print('source', nbf.name, hashlib.sha256(raw).hexdigest()[:16])
nb = json.loads(raw.decode('utf-8'))
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and '_VT_FILES = ' in src_of(c)]
assert len(idx) == 1, idx
tier = src_of(nb['cells'][idx[0]])
lines = tier.split('\n')
k = [i for i, l in enumerate(lines) if l.startswith('_VT_FILES = ')]
assert len(k) == 1
lines[k[0]] = "assert '_VT_FILES' in globals(), 'the tier cell above must run first'   # embedded tier code: reused from the tier cell"
s = '\n'.join(lines)


def rep(s, old, new):
    assert s.count(old) == 1, (old[:60], s.count(old))
    return s.replace(old, new)


s = rep(s, '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) =====',
        f'# ===== WEAK-GROUP TIER FILL (child-{args.child}): second tier pass, weak group only, ranks 2..{args.n + 1}, rank 1 untouched =====')
rule_lines = [l for l in s.split('\n') if l.startswith('VT_RULE = ')]
cfg_lines = [l for l in s.split('\n') if l.startswith('VT_CFG = ')]
assert len(rule_lines) == 1 and len(cfg_lines) == 1
pos = list(range(2, args.n + 2))
s = rep(s, rule_lines[0], f"VT_RULE = {{'mode': 'pos', 'positions': {pos}, 'strat': 'restpos', 'cmp1': True}}"
                          f"   # child-{args.child}: tier's first {args.n} new candidates at ranks 2..{args.n + 1}, weak group only")
s = rep(s, cfg_lines[0], "VT_CFG = {'BUDGET_S': 6000, 'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', "
                         f"{args.w2}], ['casmi-scorer-x1full/**/final_model.pt', {args.wx}]], 'W_TF': 0, 'W_NP': 0, "
                         f"'W_LP': 0.25, 'LP': 'vt_lp_e1.npy', 'K': {args.K}, 'NEURAL_K': {args.K}}}")
s = rep(s, "out = os.path.join(work, 'vt_lists.json')", "out = os.path.join(work, 'vt_lists_weak.json')")
s = rep(s, "'submission_before_vt.csv'", "'submission_before_vt_weak.csv'")
compile(s, 'weak_cell', 'exec')
cell = dict(cell_type='code', execution_count=None, metadata={}, outputs=[], source=s.splitlines(keepends=True))
nb['cells'].insert(idx[0] + 1, cell)
txt = json.dumps(nb, ensure_ascii=False, indent=1)
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.pop('id_no', None)
meta['id'] = f'{args.owner}/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
meta['is_private'] = True
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
base = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
assert base.startswith('exp002 child-'), base[:40]
parent = base.split(' = ')[0][len('exp002 '):]
msg = (f'exp002 child-{args.child} = {parent} + weak-group tier fill (second tier pass, library < 0.825 / no ExtLib change / '
       f'positive only: the tier\'s first {args.n} new candidates at ranks 2-{args.n + 1}, rank 1 untouched; K {args.K}, '
       f'neural weights {args.w2} / {args.wx}); ' + base[len('exp002 '):])
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST.name, size, 'bytes')
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
