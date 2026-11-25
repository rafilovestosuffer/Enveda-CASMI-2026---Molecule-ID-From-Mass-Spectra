"""Which (parent) rule explains the products vt0 left out? Reads stage A's per-parent counts (par*.npz) and the pool.

Per parent: n_unique products, n_in_vt0, n_in_pool, n_neither (in neither vt0 nor the pool). Prints how n_neither depends
on the parent's product count, mass and heavy-atom count, and tests simple candidate rules (per-parent product cap,
parent mass / heavy-atom cap) by how much of n_neither they explain.
usage: python vt0_filter_check.py RUN_GLOB POOL_META
"""
import glob
import sys

import numpy as np
import pandas as pd

runs = sorted(glob.glob(sys.argv[1]))
P = []
for r in runs:
    for f in glob.glob(f'{r}/outputs/par*.npz'):
        d = np.load(f)
        P.append(pd.DataFrame({k: d[k] for k in d.files}))
P = pd.concat(P, ignore_index=True).sort_values('row').reset_index(drop=True)
pool = pd.read_parquet(sys.argv[2], columns=['mass', 'n_heavy', 'src'])
P = P.join(pool, on='row')
print('parents', len(P), 'of', len(pool), '| products', int(P.n_products.sum()), 'unique per parent', int(P.n_unique.sum()),
      '| in vt0', int(P.n_in_vt0.sum()), 'in pool', int(P.n_in_pool.sum()), 'neither', int(P.n_neither.sum()))
P['has_neither'] = P.n_neither > 0
P['frac_neither'] = P.n_neither / P.n_unique.clip(lower=1)
print('\nparents with any product outside vt0 and pool:', int(P.has_neither.sum()))
print('\nby parent product count (unique):')
bins = [0, 16, 32, 64, 96, 128, 160, 192, 256, 384, 512, 10**6]
g = P.groupby(pd.cut(P.n_unique, bins))
print(g.agg(parents=('row', 'size'), neither=('n_neither', 'sum'), frac_parents_with=('has_neither', 'mean'),
            mean_frac=('frac_neither', 'mean')).to_string())
print('\nby parent mass:')
g = P.groupby(pd.cut(P.mass, [0, 100, 150, 200, 300, 400, 500, 600, 800, 1000, 1500, 1e5]))
print(g.agg(parents=('row', 'size'), neither=('n_neither', 'sum'), frac_parents_with=('has_neither', 'mean'),
            mean_frac=('frac_neither', 'mean')).to_string())
print('\nby heavy atoms:')
g = P.groupby(pd.cut(P.n_heavy, [0, 10, 20, 30, 40, 50, 60, 70, 80, 100, 1000]))
print(g.agg(parents=('row', 'size'), neither=('n_neither', 'sum'), frac_parents_with=('has_neither', 'mean'),
            mean_frac=('frac_neither', 'mean')).to_string())
print('\nparents whose products are ALL outside vt0 (n_in_vt0 == 0, n_neither > 0):',
      int(((P.n_in_vt0 == 0) & (P.n_neither > 0)).sum()), 'holding', int(P.n_neither[(P.n_in_vt0 == 0)].sum()), 'products')
print('parents with SOME products in vt0 and some outside:', int(((P.n_in_vt0 > 0) & (P.n_neither > 0)).sum()),
      'holding', int(P.n_neither[(P.n_in_vt0 > 0)].sum()), 'products')
print('\nsource of parents with all products outside vt0:', P[(P.n_in_vt0 == 0) & (P.n_neither > 0)].src.value_counts().to_dict(),
      '| all parents:', P.src.value_counts().to_dict())
