"""D-2026-11-08-02: child-095 = popwenman/casmi26-0482-gold-apex-v22 (Version 22 + v8 timsTOF mass prior, public 0.481/0.482 on
several accounts) with one change: the pinned-sources cell is child-086's, whose frozen pipeline differs from popwenman's only in
the PubChem pass-2 shortlist literal PC_N1 5,000 -> 15,000 (expA182 arm A1 PASS, D-2026-10-29-08; in Pick B since child-084).
Every other code cell is byte-identical to popwenman's notebook (asserted), including COMMIT_MODE 'fast' and his scorer v80
kernel source.
    python EXP/EXP002/kernels/build_c095.py   (PUB_DIR, default <main checkout>/tmp/pub_1108, holds the pulled notebook)"""
import json, os, glob, copy, re, base64
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
PUB = os.environ.get('PUB_DIR', 'C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/pub_1108')
src = lambda c: ''.join(c['source'])
load = lambda p: json.load(open(p, encoding='utf-8'))
pdir = PUB + '/popwenman_casmi26-0482-gold-apex-v22'
pop = load(glob.glob(pdir + '/*.ipynb')[0])
c86 = load(R + '/EXP/EXP002/kernels/c086_m1_pcn15k_midx_nens/enveda-exp002-c086-m1-pcn15k-midx-nens.ipynb')
P = [c for c in pop['cells'] if c['cell_type'] == 'code']
C = [c for c in c86['cells'] if c['cell_type'] == 'code']
assert len(P) == 15 and src(P[4]).startswith('# ') and 'FROZEN_B64' in src(C[4])

def frozen_code(s):
    nb = json.loads(base64.b64decode(re.search(r"FROZEN_B64 = '([^']+)'", s).group(1)).decode('utf-8'))
    return [src(c) for c in nb['cells'] if c['cell_type'] == 'code']
fp, fc = frozen_code(src(P[4])), frozen_code(src(C[4]))
diff = [i for i, (a, b) in enumerate(zip(fp, fc)) if a != b]
assert len(fp) == len(fc) and diff == [24], diff
a, b = fp[24], fc[24]
assert a.count('PC_N1 = 5000') == 1 and b.count('PC_N1 = 15000') == 1 and a.replace('PC_N1 = 5000', 'PC_N1 = 15000', 1) == b
strip = lambda s: re.sub(r"FROZEN_(B64|SHA256) = '[^']+'", '', s).split('\n', 1)[1]   # first line is a mojibake banner
assert strip(src(P[4])) == strip(src(C[4])), 'pinned-sources cell differs beyond the frozen payload'

nb = copy.deepcopy(pop)
code = [c for c in nb['cells'] if c['cell_type'] == 'code']
code[4]['source'] = src(C[4]).splitlines(keepends=True)
for c in code:
    c['outputs'] = []; c['execution_count'] = None
out = [src(c) for c in code]
assert [i for i, (x, y) in enumerate(zip(out, [src(c) for c in P])) if x != y] == [4]
for i, s in enumerate(out):
    compile(s, f'c095_cell_{i}', 'exec')
slug = 'enveda-exp002-c095-v22mass-pcn15k'
OUT = f'{R}/EXP/EXP002/kernels/c095_v22mass_pcn15k'; os.makedirs(OUT, exist_ok=True)
json.dump(nb, open(f'{OUT}/{slug}.ipynb', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
meta = load(pdir + '/kernel-metadata.json')
meta.pop("id_no", None); meta.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb', is_private=True)
json.dump(meta, open(f'{OUT}/kernel-metadata.json', 'w'), indent=2)
open(f'{OUT}/message.txt', 'w').write(
    "exp002 child-095 = popwenman 0482 Gold Apex V22 (Version 22 + romanrozen v8 timsTOF mass prior, scorer v80) unchanged "
    "except the frozen pipeline's PubChem pass-2 shortlist PC_N1 5,000 -> 15,000 (expA182 A1, as in child-084..086); "
    "attributed fork; D-2026-11-08-02")
print('built', OUT, meta['dataset_sources'], meta['kernel_sources'])
