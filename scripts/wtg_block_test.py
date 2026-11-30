"""Offline test of the WTG block of EXP/EXP002/kernels/p137_src/vt_runner.py (30 Nov 2026).

Runs the block's exact code (extracted from the runner, dedented) on the 250 enveda-np-examples with their own timsTOF spectra
as the 'test set' and each molecule's true structure as its 'pipeline rank 1' (oracle parents), with the local copy of the v3
casmi package (same derive.py / chem.py sizes as casmi26-v3-models/code/casmi on Kaggle). Checks that the block runs and how
often a molecule's truth is among its WTG candidates (oracle reach) and at which rank. FPNet logits are not available here, so
z is zero (ties inside a spectral-score bin keep derive order). Not a pre-registered reading.
"""
import os
import sys
import textwrap
import time

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = 'C:/Users/Rafi/Desktop/ENVEDA-CASMI'
WT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f'{ROOT}/tmp/casmi_code')
sys.path.insert(0, f'{WT}/EXP/EXP002/kernels/p137_src')
import vt_core as vc  # noqa: E402
from casmi import chem  # noqa: E402

run = open(f'{WT}/EXP/EXP002/kernels/p137_src/vt_runner.py', encoding='utf-8').read()
i0 = run.index('    if WTG:'); i1 = run.index("    json.dump(res, open(OUT, 'w'))")
block = textwrap.dedent(run[i0:i1])

te = pq.read_table(f'{ROOT}/data/raw/train.parquet', filters=[('ingest_lib', '=', 'enveda-np-examples')],
                   columns=['inchikey14', 'normalized_smiles', 'adduct', 'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']).to_pandas()
te['molecule_id'] = te.inchikey14
te['nm'] = chem.neutral_mass(te.precursor_mz.values.astype(np.float64), te.adduct.values)
groups = list(te.groupby('molecule_id', sort=False))
truth = te.drop_duplicates('inchikey14').set_index('inchikey14').normalized_smiles.to_dict()
fp0 = chem.raw_fingerprint(next(iter(truth.values())))
bits = np.arange(len(fp0))
tasks = []
for mid, sub in groups:
    nms = sub.nm.values[np.isfinite(sub.nm.values)]
    if len(nms):
        tasks.append((mid, float(np.median(nms)), np.zeros(len(bits), np.float32)))
TOWER = {m: [s] for m, s in truth.items()}
res = {m: dict(n_window=0, smiles=[], keys=[], s=[], tower_keys=[chem.score_key(s)]) for m, s in truth.items()}
ns = dict(np=np, time=time, vc=vc, chem=chem, groups=groups, tasks=tasks, TOWER=TOWER, res=res, bits=bits, MAXM=0,
          WTG={'tau': 0.2, 'minm': 4, 'k': 1, 'probe': True})
t0 = time.time()
exec(compile(block, 'wtg_block', 'exec'), ns)
hit, ranks = 0, []
for m, s in truth.items():
    k = chem.score_key(s); d = res.get(m) or {}
    if k in (d.get('keys') or []):
        hit += 1; ranks.append(d['keys'].index(k) + 1)
withc = sum(1 for d in res.values() if d.get('keys'))
print(f'molecules {len(truth)}, with WTG candidates {withc}, truth among them {hit}, rank-1 {sum(r == 1 for r in ranks)}, '
      f'rank<=3 {sum(r <= 3 for r in ranks)}, MRR contribution {sum(1 / r for r in ranks) / len(truth):.4f}, '
      f'median candidates {np.median([len(d["keys"]) for d in res.values() if d.get("keys")] or [0])}, {time.time() - t0:.0f}s')
