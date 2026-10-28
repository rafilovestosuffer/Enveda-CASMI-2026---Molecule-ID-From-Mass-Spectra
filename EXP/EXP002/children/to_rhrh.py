"""Retarget an unpushed Rafi kernel folder to the team account rhrhrhrhrh (D-2026-10-26-02: Rafi's GPU quota overdrawn
until 31 Oct). Notebook untouched (swaplib.parquet / dfp_v2_r2b_s18000.pt are found by recursive filename glob);
metadata only: owner -> rhrhrhrhrh, rafiurrahman01/enveda-swaplib -> rhrhrhrhrh/enveda-c064b-assets (the same
swaplib.parquet + the r2b checkpoint, SHA-256 in tmp/rhrh_assets/sha256.txt), Rafi's r2b kernel source dropped.
    .venv/Scripts/python.exe EXP/EXP002/children/to_rhrh.py <kernel dir> [...]
"""
import json
import sys
from pathlib import Path

ASSETS = 'rhrhrhrhrh/enveda-c064b-assets'
for d in map(Path, sys.argv[1:]):
    p = d / 'kernel-metadata.json'
    m = json.loads(p.read_text(encoding='utf-8'))
    slug = m['id'].split('/', 1)[1]
    ds = [ASSETS if x == 'rafiurrahman01/enveda-swaplib' else x for x in m.get('dataset_sources') or []]
    if ASSETS not in ds:
        ds.append(ASSETS)
    ks = [k for k in m.get('kernel_sources') or [] if k != 'rafiurrahman01/enveda-exp002-dfp-v2-r2b']
    if 'rafiurrahman01/enveda-exp002-ms2ds-export' in ks:   # 28 Oct: same ms2ds_plain/ files as a dataset (found by glob)
        ks.remove('rafiurrahman01/enveda-exp002-ms2ds-export'); ds.append('rhrhrhrhrh/enveda-ms2ds-plain')
    m.update(id=f'rhrhrhrhrh/{slug}', dataset_sources=ds, kernel_sources=ks)
    left = [x for x in ds + ks if x.startswith('rafiurrahman01/')]
    assert not left, (d, left)
    p.write_text(json.dumps(m, indent=2), encoding='utf-8')
    print('retargeted', d, m['id'], '| datasets', len(ds), '| kernel_sources', ks)
