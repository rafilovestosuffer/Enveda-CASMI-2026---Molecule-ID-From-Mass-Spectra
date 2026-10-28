"""Copy a built Rafi / rhrh kernel folder to a k4 (shahedtheboss) dry-run folder <dir>_k4 (slug + '-k4'; never queued,
never submitted). k4 cannot read Rafi / rhrh private kernels or datasets, so the swaplib, r2b checkpoint and ms2ds_plain/
come from shahedtheboss/enveda-c064b-assets-k4 (same files, SHA-256 in tmp/rhrh_assets/sha256.txt; found by glob).
    .venv/Scripts/python.exe EXP/EXP002/children/to_k4.py <kernel dir> [...]
"""
import json
import shutil
import sys
from pathlib import Path

ASSETS = 'shahedtheboss/enveda-c064b-assets-k4'
SWAP = {'rafiurrahman01/enveda-swaplib', 'rhrhrhrhrh/enveda-c064b-assets', 'rhrhrhrhrh/enveda-ms2ds-plain'}
DROP = {'rafiurrahman01/enveda-exp002-dfp-v2-r2b', 'rafiurrahman01/enveda-exp002-ms2ds-export'}
for d in map(Path, sys.argv[1:]):
    out = d.with_name(d.name + '_k4')
    shutil.rmtree(out, ignore_errors=True); shutil.copytree(d, out)
    m = json.loads((out / 'kernel-metadata.json').read_text(encoding='utf-8'))
    slug = m['id'].split('/', 1)[1] + '-k4'
    nb = out / m['code_file']; nb.rename(out / f'{slug}{nb.suffix}')
    ds = [x for x in m.get('dataset_sources') or [] if x not in SWAP] + [ASSETS]
    ks = [k for k in m.get('kernel_sources') or [] if k not in DROP]
    m.update(id=f'shahedtheboss/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}{nb.suffix}', dataset_sources=ds,
             kernel_sources=ks)
    left = [x for x in ds + ks if x.startswith(('rafiurrahman01/', 'rhrhrhrhrh/'))]
    assert not left, (d, left)
    (out / 'kernel-metadata.json').write_text(json.dumps(m, indent=2), encoding='utf-8')
    (out / 'message.txt').unlink(missing_ok=True)
    print('k4 copy', out, m['id'], '| datasets', len(ds), '| kernel_sources', ks)
