"""expA160 (local): which sibling edits in the organizer's 250 NP examples do engine 1's derive rules and SWAP cover?
Oracle parents (true sibling structures), production tolerances; read-only analysis."""
import sys, time, json
import numpy as np, pandas as pd
sys.path.insert(0, 'external/v4b_pkg/code')
from casmi import chem, derive as D
from rdkit import Chem, DataStructs, RDLogger
from rdkit.Chem import AllChem, rdMMPA, rdFMCS
from rdkit.Chem.Descriptors import ExactMolWt
RDLogger.DisableLog('rdApp.*')
tr = pd.read_parquet('data/raw/train.parquet', columns=['ingest_lib', 'normalized_smiles', 'inchikey14'])
np_ = tr[tr.ingest_lib == 'enveda-np-examples'].drop_duplicates('inchikey14').reset_index(drop=True)
print('NP structures', len(np_))
smi = np_.normalized_smiles.tolist(); key = np_.inchikey14.tolist()
mols = [Chem.MolFromSmiles(s) for s in smi]
mass = np.array([ExactMolWt(m) for m in mols])
fps = [AllChem.GetMorganFingerprintAsBitVect(m, 2, 2048) for m in mols]
T = np.array([DataStructs.BulkTanimotoSimilarity(f, fps) for f in fps]); np.fill_diagonal(T, 0)
SL = pd.read_parquet('tmp/ds_swaplib/swaplib.parquet'); LS = SL['sub'].values; LM = SL['mass'].values.astype(np.float64)
MH = 1.00782503207; CM = {}
def heavy(s):
    s = s.replace('Cl', 'X').replace('Br', 'Y'); return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')
def cm(fr):
    v = CM.get(fr)
    if v is None:
        m = Chem.MolFromSmiles(fr.replace('[*:1]', '[H]')); v = ExactMolWt(m) if m is not None else np.nan; CM[fr] = v
    return v
def swap_keys(psmi, target, tol):     # production SWAP generation (child-066 / child-071 caps), keys of all products
    out = set(); pm = Chem.MolFromSmiles(psmi)
    try:
        frs = rdMMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
    except Exception:
        return out
    n_p = 0; prods = {}
    for _c, ch in frs:
        parts = ch.split('.')
        if len(parts) != 2:
            continue
        a, b = parts; big, small = (a, b) if heavy(a) >= heavy(b) else (b, a)
        if heavy(small) > 30:
            continue
        mb = cm(big)
        if not np.isfinite(mb):
            continue
        need = target - mb + 2 * MH
        lo = np.searchsorted(LM, need - tol, 'left'); hi = np.searchsorted(LM, need + tol, 'right'); used, bm = 0, None
        for j in range(lo, hi):
            s2 = LS[j]
            if s2 == small:
                continue
            if bm is None:
                bm = Chem.MolFromSmiles(big)
            sm = Chem.MolFromSmiles(s2)
            if sm is None:
                continue
            try:
                pz = Chem.molzip(bm, sm); Chem.SanitizeMol(pz); ps = Chem.MolToSmiles(pz)
            except Exception:
                continue
            if ps in prods:
                continue
            prods[ps] = 1; used += 1; n_p += 1
            if used >= 40 or n_p >= 200:
                break
        if n_p >= 200:
            break
        if len(prods) >= 1500:
            break
    for ps in prods:
        std = chem.standardize_smiles(ps)
        k = chem.score_key(std) if std else None
        if k:
            out.add(k[:14])
    return out
import os
rows = pd.read_parquet('tmp/np_edit_types.parquet').to_dict('records') if os.path.exists('tmp/np_edit_types.parquet') else []
done = {int(r['i']) for r in rows}; t0 = time.time()
for i in range(len(smi)):
    if i in done:
        continue
    nb = [j for j in np.argsort(-T[i])[:5] if T[i, j] >= 0.5]
    tol = max(0.004, mass[i] * 10e-6)
    r = dict(i=i, nn_tan=float(T[i].max()), n_nb=len(nb), rule=0, swap=0, iso_nb=0, mcs_frac=np.nan, dm_best=np.nan)
    for j in nb:
        dm = mass[i] - mass[j]
        if abs(dm) < 0.005:
            r['iso_nb'] = 1
        if not r['rule'] and abs(dm) <= 200:
            ks = set()
            for s2 in D.derive(smi[j], dm, tol=tol, max_steps=2, max_per_analog=300):
                st = chem.standardize_smiles(s2); k = chem.score_key(st) if st else None
                if k: ks.add(k[:14])
            r['rule'] = int(key[i] in ks)
        if not r['swap']:
            r['swap'] = int(key[i] in swap_keys(smi[j], mass[i], tol))
    if nb:
        j = nb[0]; r['dm_best'] = float(mass[i] - mass[j])
        try:
            res = rdFMCS.FindMCS([mols[i], mols[j]], timeout=2, ringMatchesRingOnly=True, completeRingsOnly=True)
            r['mcs_frac'] = res.numAtoms / mols[i].GetNumHeavyAtoms()
        except Exception:
            pass
    rows.append(r)
    if (i + 1) % 10 == 0:
        pd.DataFrame(rows).to_parquet('tmp/np_edit_types.parquet', index=False)
    if (i + 1) % 50 == 0:
        R = pd.DataFrame(rows); print(i + 1, f'{time.time() - t0:.0f}s', 'nb', int((R.n_nb > 0).sum()), 'rule', int(R.rule.sum()), 'swap', int(R.swap.sum()), 'either', int(((R.rule + R.swap) > 0).sum()), flush=True)
R = pd.DataFrame(rows); R.to_parquet('tmp/np_edit_types.parquet', index=False)
has = R.n_nb > 0; cov = (R.rule + R.swap) > 0
summ = dict(n=len(R), with_nb_t05=int(has.sum()), nn_t07=int((R.nn_tan >= 0.7).sum()), rule=int(R.rule.sum()), swap=int(R.swap.sum()),
            swap_only=int(((R.swap == 1) & (R.rule == 0)).sum()), either=int(cov.sum()),
            uncovered_with_nb=int((has & ~cov).sum()), uncovered_iso=int((has & ~cov & (R.iso_nb == 1)).sum()),
            uncovered_mcs_ge_08=int((has & ~cov & (R.mcs_frac >= 0.8)).sum()),
            uncovered_dm_abs_med=float(R.loc[has & ~cov, 'dm_best'].abs().median()))
print(json.dumps(summ))
d = R.loc[has & ~cov, 'dm_best'].round(2).value_counts().head(15); print(d.to_string())
