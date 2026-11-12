"""D-2026-11-08-01: child-094 = child-086 + romanrozen's v8 timsTOF mass-accuracy prior (V8 = 'MASS'), copied unchanged from
popwenman/casmi26-0482-gold-apex-v22 (public 0.481/0.482):
  * ranks 2-25: candidates more than 3 ppm from the instrument centre (-1.5 ppm) lose up to 0.15 (full at 8 ppm);
  * rank 1: a leader more than 5 ppm off, with library match < 0.9, gives way to the first of ranks 2-3 inside 3 ppm.
Also taken: popwenman's fast-commit guards (cells 7, 8 and the audit cell), so a 'fast' commit costs minutes of GPU and the
scoring rerun still runs every stage. Nothing else of Version 22 is taken (MIDX weights, LIB_HIT_GATE 0.87, PC_N1 15,000 and
the second scorer stay child-086's; the second scorer is attached as bgunshui/casmi26-scorer-v2-model, as in child-087).
    python EXP/EXP002/kernels/build_c094.py   (PUB_DIR, default <main checkout>/tmp/pub_1108, holds the pulled popwenman notebook)
Writes c094_m1_midx_nens_mass (COMMIT_MODE 'fast', rafiurrahman01: the copy that is submitted) and k4_c094_smoke
(COMMIT_MODE 'smoke', shahedtheboss: validation run only, never submitted). The two differ only in the COMMIT_MODE literal."""
import json, os, glob, copy, textwrap
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
PUB = os.environ.get('PUB_DIR', 'C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/pub_1108')
src = lambda c: ''.join(c['source'])
load = lambda p: json.load(open(p, encoding='utf-8'))
pop = load(glob.glob(PUB + '/popwenman_casmi26-0482-gold-apex-v22/*.ipynb')[0])
c86 = load(R + '/EXP/EXP002/kernels/c086_m1_pcn15k_midx_nens/enveda-exp002-c086-m1-pcn15k-midx-nens.ipynb')
P = [c for c in pop['cells'] if c['cell_type'] == 'code']
C = [c for c in c86['cells'] if c['cell_type'] == 'code']
assert len(P) == 15 and len(C) == 13, (len(P), len(C))
for i in (3, 6, 9, 10):
    assert src(P[i]) == src(C[i]), i

def setsrc(c, s):
    c['source'] = s.splitlines(keepends=True); c['outputs'] = []; c['execution_count'] = None

# cell 0: append popwenman's v8 configuration block (V8 = 'MASS')
p0 = src(P[0]); blk = p0[p0.index('# ── v8 (romanrozen) ──'):]
assert "V8 = 'MASS'" in blk and blk.rstrip().endswith('{..: {smiles: ppm}}')
c0 = src(C[0]); assert c0.rstrip().endswith('OUTSIDER_FILL = True')
c0 = c0.rstrip('\n') + '\n\n' + blk.rstrip('\n') + '\n'

# cell 7: fast branch -> popwenman's (dummy unique lists, no SystemExit); his else-branch must equal child-086's code
FAST = "if not PIPELINE_DONE and not IS_RERUN and COMMIT_MODE == 'fast':\n"
p7, c7 = src(P[7]), src(C[7])
assert p7.count(FAST) == 1 and c7.count(FAST) == 1
c_head, p_head = c7[:c7.index(FAST)], p7[:p7.index(FAST)]
c_after = c7[c7.index("if not PIPELINE_DONE:\n", c7.index(FAST)):]
p_else = p7[p7.index('\nelse:\n', p7.index(FAST)) + len('\nelse:\n'):]
assert textwrap.dedent(p_else) == c_after, 'cell 7: popwenman else-branch is not child-086 code'
new7 = c_head + p7[p7.index(FAST):]          # keep child-086's head (its bundle swap), popwenman's guarded tail

# cell 8: popwenman wraps child-086's body in a fast guard
p8, c8 = src(P[8]), src(C[8])
K = 'from parallax_physical import apply'
_pt = p8[p8.index('    ' + K):].split('\n'); _cut = next(i for i, l in enumerate(_pt) if l and not l.startswith('    '))
assert '\n'.join([l[4:] for l in _pt[:_cut]] + _pt[_cut:]) == c8[c8.index(K):], 'cell 8 differs beyond the guard'
new8 = c8[:c8.index(K)] + p8[p8.index('import sys, traceback, json, shutil'):]
assert new8.count(K) == 1

# final layer (child-086 cell 11): the v8 penalty enters the ranks 2-25 sort
OLD = '            rest.sort(key=_score_cand, reverse=True)\n'
NEW = ("            _v8_pen = MASS_PEN.get(str(mid), {})   # v8: 0.0 for every candidate when the mass prior is off\n"
       "            rest.sort(key=lambda _s: _score_cand(_s) + _v8_pen.get(_s, 0.0), reverse=True)\n")
c11 = src(C[11]); assert c11.count(OLD) == 1 and src(P[12]).count(NEW) == 1
new11 = c11.replace(OLD, NEW)

# audit cell: popwenman's fast guard
p14, c12 = src(P[14]), src(C[12])
assert c12.count('\nif SHOW:\n') == 1 and p14.count('\nelif SHOW:\n') == 1
new12 = c12.replace('\nif SHOW:\n', "\nif not PIPELINE_DONE and not IS_RERUN and COMMIT_MODE == 'fast':\n"
                    "    print('Fast commit: skipping layer audit plot.')\nelif SHOW:\n", 1)
assert new12[new12.index('elif SHOW:'):].rstrip('\n') == p14[p14.index('elif SHOW:'):].rstrip('\n'), 'audit cell body differs'

def build(mode):
    nb = copy.deepcopy(c86)
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    s0 = c0.replace("COMMIT_MODE = 'smoke'", f"COMMIT_MODE = '{mode}'", 1)
    assert f"COMMIT_MODE = '{mode}'" in s0
    for c, s in ((code[0], s0), (code[7], new7), (code[8], new8), (code[11], new11), (code[12], new12)):
        setsrc(c, s)
    for c in code:
        c['outputs'] = []; c['execution_count'] = None
    mass_cell, lead_cell = copy.deepcopy(P[11]), copy.deepcopy(P[13])
    for c in (mass_cell, lead_cell):
        c['outputs'] = []; c['execution_count'] = None
    idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code']
    nb['cells'].insert(idx[11] + 1, lead_cell)     # v8 rank-1 rule right after the final layer
    nb['cells'].insert(idx[10] + 1, mass_cell)     # mass table right after the provenance cell
    out = [src(c) for c in nb['cells'] if c['cell_type'] == 'code']
    assert len(out) == 15 and out[11].startswith('# ── v8 · mass prior table') and out[13].startswith('# ── v8 · mass rank-1 rule')
    for i, s in enumerate(out):
        compile(s, f'c094_cell_{i}', 'exec')
    return nb

meta86 = load(R + '/EXP/EXP002/kernels/c086_m1_pcn15k_midx_nens/kernel-metadata.json')
for folder, owner, mode in (('c094_m1_midx_nens_mass', 'rafiurrahman01', 'fast'), ('k4_c094_smoke', 'shahedtheboss', 'smoke')):
    slug = 'enveda-exp002-c094-m1-midx-nens-mass' + ('' if mode == 'fast' else '-smoke')
    OUT = f'{R}/EXP/EXP002/kernels/{folder}'; os.makedirs(OUT, exist_ok=True)
    json.dump(build(mode), open(f'{OUT}/{slug}.ipynb', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    meta = dict(meta86)
    meta.update(id=f'{owner}/{slug}', title=slug.replace('-', ' '), code_file=slug + '.ipynb',
                dataset_sources=meta86['dataset_sources'] + ['bgunshui/casmi26-scorer-v2-model'], kernel_sources=[])
    json.dump(meta, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
    print('built', OUT, mode)
open(f'{R}/EXP/EXP002/kernels/c094_m1_midx_nens_mass/message.txt', 'w').write(
    "exp002 child-094 = child-086 + romanrozen v8 timsTOF mass prior (V8='MASS', copied from popwenman 0482 Gold Apex V22): "
    "ranks 2-25 penalty beyond 3 ppm of -1.5 ppm (max 0.15 at 8 ppm); leader > 5 ppm off with library < 0.9 gives way to "
    "the first of ranks 2-3 inside 3 ppm; lab dbdrop +0.0062 [+0.0008, +0.0142]; D-2026-11-08-01")
