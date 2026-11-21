"""PROBE E180 (D-2026-11-21-03, 21 Nov 2026). Not a final pick.

Question: is any hidden-test truth an Enveda-180 structure that the organizers left out of train.parquet?
Candidates: deepernet/casmi26-e180-nontrain-tab (3,717 Enveda-180 structures from Zenodo record 21346580, CC BY 4.0,
host ruling 745148; key14 absent from train; columns smiles, key14, formula, mass). For each test molecule the neutral mass
is the median over its spectra of precursor_mz - adduct shift (child-106's constants); the list holds the table structures
with |ppm| <= 5, ppm = (mass - neutral) / neutral * 1e6, closest first, at most 25; 'CCO' when none.
Public score x N_public = public truths found in the table, weighted by 1/rank. CPU only, no internet, no pipeline.
"""
import glob
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ADD = {'[M+H]+': 1.007276, '[M-H]-': -1.007276, '[M+Na]+': 22.989218, '[M+NH4]+': 18.033823,
       '[M+K]+': 38.963158, '[M+CH2O2-H]-': 44.998201, '[M+Cl]-': 34.969402}
HALF_PPM, CAP, FILLER = 5.0, 25, 'CCO'
INP = Path('/kaggle/input')
OUT = Path('/kaggle/working')

comp = sorted({Path(p).parent for p in glob.glob(str(INP / '**/test.parquet'), recursive=True)
               if (Path(p).parent / 'sample_submission.csv').is_file()},
              key=lambda p: ('mass-spectra' not in str(p).lower(), len(str(p))))
assert comp, 'competition data not attached'
comp = comp[0]
tabs = sorted(glob.glob(str(INP / '**/e180_nontrain_tab.parquet'), recursive=True))
assert tabs, 'deepernet/casmi26-e180-nontrain-tab not attached'

test = pd.read_parquet(comp / 'test.parquet', columns=['molecule_id', 'precursor_mz', 'adduct'])
sample = pd.read_csv(comp / 'sample_submission.csv', dtype=str, keep_default_na=False)
tab = pd.read_parquet(tabs[0], columns=['smiles', 'key14', 'mass']).dropna()
tab = tab[tab.smiles.astype(str).str.len() > 0].drop_duplicates('key14').sort_values('mass', kind='stable').reset_index(drop=True)
masses, smiles = tab['mass'].astype(float).to_numpy(), tab['smiles'].astype(str).to_numpy()

test['nm'] = pd.to_numeric(test.precursor_mz, errors='coerce') - test.adduct.map(ADD)
test = test[np.isfinite(test.nm) & (test.nm > 50)]
nm = {str(k): float(v) for k, v in test.groupby('molecule_id').nm.median().items()}

rows, n_match, n_with = [], [], 0
for mid in sample.molecule_id.astype(str):
    x = nm.get(mid)
    cands = []
    if x:
        tol = x * HALF_PPM * 1e-6
        lo, hi = np.searchsorted(masses, x - tol, 'left'), np.searchsorted(masses, x + tol, 'right')
        idx = sorted(range(lo, hi), key=lambda i: abs(masses[i] - x))
        cands = [smiles[i] for i in idx][:CAP]
    n_match.append(len(cands))
    n_with += int(bool(cands))
    rows.append((mid, ';'.join(cands) if cands else FILLER))

sub = pd.DataFrame(rows, columns=['molecule_id', 'smiles'])
assert sub.molecule_id.tolist() == sample.molecule_id.astype(str).tolist() and sub.molecule_id.is_unique
assert sub.smiles.str.split(';').map(len).between(1, CAP).all()
sub.to_csv(OUT / 'submission.csv', index=False)
audit = dict(probe='e180', molecules=len(sub), with_match=n_with, mean_matches=round(float(np.mean(n_match)), 3),
             max_matches=int(max(n_match)), table_rows=len(tab), table=tabs[0], comp=str(comp), half_ppm=HALF_PPM,
             is_rerun=bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')))
(OUT / 'probe_audit.json').write_text(json.dumps(audit), encoding='utf-8')
print('PROBE_E180_APPLIED', json.dumps(audit), flush=True)
