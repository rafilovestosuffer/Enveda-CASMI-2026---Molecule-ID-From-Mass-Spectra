"""Paired tier-only probes P136P / P136W (D-2026-11-30-03), rhrh, measurement only.

Base = our VNEWO probe notebook (rhrhrhrhrh/enveda-exp002-p122-vnewo, public 0.020 = ishankarnick's 'two scorers' tier-only
probe, also 0.020): the pinned 0.509 notebook with VT_RULE mode 'vnew' (the tier's new candidates alone, stratum molecules,
'C' elsewhere) and VT_CFG LOUD. Both probes change only its tier cell, as build_c136_ps.py does for child-136:
  P136P: + parent-spectrum evidence exactly as the public 0.512 notebook (embedded vt_core / vt_runner = ps512's, PS w 1.0,
         minm 4, gate False). Replicates ishankarnick's 'two scorers + PS' tier-only probe (0.023) on our account.
  P136W: P136P + within-test parents (PS 'wt': True; embedded files = p136_src/, the ps512 files + the wt path): every test
         molecule's own consensus query spectrum stands for its pipeline rank-1 structure (pool pid via pool_meta key), so a tier
         row whose parent is another test molecule's rank 1 gets the modified cosine against that molecule's spectrum; the best
         of library and within-test parent spectra counts; a molecule never serves as its own parent. Without 'wt' the patched
         evidence function equals the public rule.
usage: python build_p136.py --tag P136P|P136W
"""
import argparse
import ast
import base64
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'rhrh-enveda-exp002-p122-vnewo'
SRC_SHA = '1441ed714866ba465a5dda4a33fe2d5bc171d81313293c2fd1317879a13d8044'
PS_CELL = HERE / 'ps512_src' / 'tier_cell_ps512.py'
PS_SHA = 'f9adc25c470147c56e5c1e6a362e57f63f84762c91e8c6e24fb00672ba0314e2'
WT_SHA = {'vt_core.py': '08aa58da0d866cc13e8066f665f6036ec9accb1f104bdf23a08528492398c17b',
          'vt_runner.py': '81e5fcd60e9c86939010f5a32068462b529325411773c672a8b7b983de4dc2e1'}
TIER_HEAD = '# ===== VIRTUAL NATURAL-PRODUCT TIER (casmi26-vt0) ====='
SLUG = {'P136P': 'enveda-exp002-p136p-vnewps', 'P136W': 'enveda-exp002-p136w-vnewpswt'}

ap = argparse.ArgumentParser()
ap.add_argument('--tag', required=True, choices=sorted(SLUG))
args = ap.parse_args()
slug = SLUG[args.tag]

ps_raw = PS_CELL.read_bytes()
assert hashlib.sha256(ps_raw).hexdigest() == PS_SHA
ps = ps_raw.decode('utf-8')
assert '\r' not in ps


def one_line(s, prefix):
    ls = [l for l in s.split('\n') if l.startswith(prefix)]
    assert len(ls) == 1, (prefix, len(ls))
    return ls[0]


def vt_files(s):
    return {k: base64.b64decode(v) for k, v in ast.literal_eval(one_line(s, '_VT_FILES = ')[len('_VT_FILES = '):]).items()}


files = vt_files(ps)
if args.tag == 'P136W':
    for k, h in WT_SHA.items():
        b = (HERE / 'p136_src' / k).read_bytes()
        assert hashlib.sha256(b).hexdigest() == h and b'\r' not in b, k
        assert len(b) > len(files[k])
        files[k] = b
files_line = '_VT_FILES = ' + repr({k: base64.b64encode(v).decode('ascii') for k, v in files.items()})
if args.tag == 'P136P':
    assert files_line == one_line(ps, '_VT_FILES = '), 'P136P must embed the public files byte for byte'
PS_NEURAL = one_line(ps, "        cfg['NEURAL'] = ")
PS_BLOCK = ps[ps.index("    if cfg.get('PS'):"):ps.index("    if cfg.get('EXTRA'):")]
ps_cfg = "'PS': {'w': 1.0, 'minm': 4, 'gate': False" + (", 'wt': True" if args.tag == 'P136W' else '') + '}'

raw = (SRC / f'{SRC.name[len("rhrh-"):]}.ipynb').read_bytes()
assert hashlib.sha256(raw).hexdigest() == SRC_SHA
nb = json.loads(raw.decode('utf-8'))
idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ''.join(c['source']).startswith(TIER_HEAD)]
assert len(idx) == 1
c = nb['cells'][idx[0]]
s0 = ''.join(c['source'])
assert set(vt_files(s0)) == set(files)
s = s0.replace(one_line(s0, '_VT_FILES = '), files_line, 1)
OLD_NEURAL = "        cfg['NEURAL'] = [[_vt_find(pat), w] for pat, w in cfg['NEURAL']]"
assert s.count(OLD_NEURAL) == 1
s = s.replace(OLD_NEURAL, PS_NEURAL, 1)
ANCHOR = "    if cfg.get('EXTRA'):"
assert s.count(ANCHOR) == 1 and "cfg.get('PS')" not in s
s = s.replace(ANCHOR, PS_BLOCK + ANCHOR, 1)
cfg_line = one_line(s, 'VT_CFG = ')
assert cfg_line.endswith('}') and "'LOUD': True" in cfg_line
s = s.replace(cfg_line, cfg_line[:-1] + ', ' + ps_cfg + '}', 1)
rule = one_line(s, 'VT_RULE = ')
assert rule == one_line(s0, 'VT_RULE = ') and "'mode': 'vnew'" in rule
s = s.replace(rule, rule.split('   # probe')[0] + f"   # probe {args.tag} (D-2026-11-30-03): the tier's new candidates alone (stratum only, 'C' elsewhere)", 1)
compile(s, 'vt_cell', 'exec')
assert '\r' not in s
c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
nb0 = json.loads(raw.decode('utf-8'))
for j, (a, b) in enumerate(zip(nb0['cells'], nb['cells'])):
    if j != idx[0]:
        assert a == b, j
# push limit 1 MiB (as build_p126g.py): the markdown cells (no effect on execution) are replaced by one short header
nb['cells'] = [dict(cell_type='markdown', metadata={}, source=[
    f"{slug}: built by EXP/EXP002/kernels/build_p136.py (D-2026-11-30-03) from {SRC.name} (sha256 {SRC_SHA[:16]}); "
    f"only the virtual-tier cell differs, markdown dropped."])] + [x for x in nb['cells'] if x['cell_type'] != 'markdown']
_want = [x for i, x in enumerate(nb0['cells']) if x['cell_type'] == 'code' and i < idx[0]] + [c] + \
    [x for i, x in enumerate(nb0['cells']) if x['cell_type'] == 'code' and i > idx[0]]
assert [x for x in nb['cells'] if x['cell_type'] == 'code'] == _want

DST = HERE / f'rhrh-{slug}'
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
txt = json.dumps(nb, ensure_ascii=False, indent=1)
(DST / f'{slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'rhrhrhrhrh/{slug}'
meta['title'] = slug.replace('-', ' ')
meta['code_file'] = f'{slug}.ipynb'
meta['dataset_sources'] = sorted(set(meta['dataset_sources']) | {'ishankarnick/casmi26-vtpid'})
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
if args.tag == 'P136P':
    msg = ("exp002 PROBE P136P (D-2026-11-30-03): VNEWO (the 0.509 notebook's virtual tier, new candidates only, VT_RULE mode vnew, "
           "stratum molecules, C elsewhere; public 0.020) + the public 0.512 notebook's parent-spectrum evidence in the tier order "
           "(PS w 1.0, minm 4); replicates ishankarnick's 'two scorers + PS' tier-only probe (0.023). Not a final pick.")
else:
    msg = ("exp002 PROBE P136W (D-2026-11-30-03): P136P + within-test parents: each test molecule's own query spectrum stands for "
           "its pipeline rank-1 structure, so tier rows derived from another test molecule's rank 1 get the modified cosine against "
           "that molecule's spectrum (best of library and within-test parent spectra; never itself); read against P136P. Not a final pick.")
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; sha256', hashlib.sha256((DST / f'{slug}.ipynb').read_bytes()).hexdigest())
assert size < 1_048_576
