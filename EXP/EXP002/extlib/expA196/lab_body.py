# expA196 (D-2026-11-09-01) kernel body. build.py prepends H_KEYS = [...]. Matching code = the public 'apex-extlib' overlay
# (ozertuu / alexchilton) verbatim: source loading, calc_cosine, 10 ppm + 0.002 Da, ion mode, K = 4. No library_max protection.
import os, glob, time, json
import numpy as np, pandas as pd
import pyarrow.dataset as ds
t0 = time.time()
inp = '/kaggle/input'
tr_path = sorted(glob.glob(inp + '/**/train.parquet', recursive=True), key=len)[0]
cols = ['ingest_lib', 'inchikey14', 'normalized_smiles', 'ionization_mode', 'adduct', 'precursor_mz', 'ms2_mzs',
        'ms2_normalized_intensities']
d = ds.dataset(tr_path)
flt = (ds.field('ingest_lib') == 'enveda-np-examples') | ((ds.field('ingest_lib') == 'enveda-180') & ds.field('inchikey14').isin(H_KEYS))
q = d.to_table(columns=cols, filter=flt).to_pandas()
q['panel'] = np.where(q.ingest_lib == 'enveda-np-examples', 'N', 'H')
q['mid'] = np.where(q.panel == 'H', 'H:' + q.inchikey14.astype(str), 'N:' + q.normalized_smiles.astype(str))
print('query rows', q.panel.value_counts().to_dict(), 'molecules', q.groupby('panel').mid.nunique().to_dict(), flush=True)

queries = {}
for r in q.itertuples(index=False):
    m = np.asarray(r.ms2_mzs, dtype=np.float64)
    it = np.asarray(r.ms2_normalized_intensities, dtype=np.float64)
    prec = float(r.precursor_mz)
    mode = 1 if 'pos' in str(r.ionization_mode).lower() else -1
    ok = (m > 0) & (it > 0) & (m <= prec + 0.5)
    m, it = m[ok], it[ok]
    o = np.argsort(m)
    queries.setdefault(r.mid, []).append(dict(mz=m[o], it=it[o], prec=prec, mode=mode))
truth = {r.mid: (str(r.inchikey14), str(r.normalized_smiles)) for r in q.drop_duplicates('mid').itertuples(index=False)}

refs = []   # (mode, prec, mz, it, key, smiles, nm, source)
meta_hits = sorted(glob.glob(inp + '/**/ext_meta.parquet', recursive=True), key=len)
mz_hits = sorted(glob.glob(inp + '/**/ext_mz.npy', recursive=True), key=len)
in_hits = sorted(glob.glob(inp + '/**/ext_in.npy', recursive=True), key=len)
mass_hits = sorted(glob.glob(inp + '/**/ext_mass.parquet', recursive=True), key=len)
meta_df = pd.read_parquet(meta_hits[0])
mz_all = np.load(mz_hits[0], mmap_mode='r')
in_all = np.load(in_hits[0], mmap_mode='r')
mass_df = pd.read_parquet(mass_hits[0]) if mass_hits else None
print('takumu meta', len(meta_df), 'mz', mz_all.shape, 'mass', None if mass_df is None else (len(mass_df), list(mass_df.columns)), flush=True)
if mass_df is not None and 'exact_mass' in mass_df.columns:          # verbatim public rule
    meta_df['exact_mass'] = mass_df['exact_mass'].values
    meta_df = meta_df[meta_df['exact_mass'].notna() & (meta_df['exact_mass'] > 0)].copy()
for idx, row in meta_df.iterrows():
    try:
        mode = 1 if 'pos' in str(row.get('ionization_mode', 'pos')).lower() else -1
        prec = float(row['precursor_mz'])
        nm = float(row.get('exact_mass', prec - (1.007276 * mode)))
        smi = str(row['normalized_smiles'])
        key = str(row.get('inchikey14', ''))
        mz_p = np.asarray(mz_all[idx], dtype=np.float64)
        it_p = np.asarray(in_all[idx], dtype=np.float64)
        mask = (mz_p > 0) & (it_p > 0)
        mz_p, it_p = mz_p[mask], it_p[mask]
        if len(mz_p) < 3:
            continue
        o = np.argsort(mz_p)
        refs.append((mode, prec, mz_p[o], it_p[o], key, smi, nm, 'A'))
    except Exception:
        continue
nA = len(refs)
print('source A refs', nA, f'{time.time() - t0:.0f}s', flush=True)
mb_hits = sorted(glob.glob(inp + '/**/spectra.parquet', recursive=True), key=lambda p: ('massbank' not in p.lower(), len(p)))
mb_df = pd.read_parquet(mb_hits[0], columns=['smiles', 'exact_mass', 'ion_mode', 'mzs', 'intensities', 'is_casmi_subset'])
mb_df = mb_df[(~mb_df.is_casmi_subset.astype(bool)) & mb_df.smiles.notna()]
for row in mb_df.itertuples(index=False):
    try:
        mode = 1 if 'pos' in str(row.ion_mode).lower() else -1
        nm = float(row.exact_mass)
        prec = nm + (1.007276 * mode)
        smi = str(row.smiles)
        mz_p = np.asarray(row.mzs, dtype=np.float64)
        it_p = np.asarray(row.intensities, dtype=np.float64)
        mask = (mz_p > 0) & (it_p > 0)
        mz_p, it_p = mz_p[mask], it_p[mask]
        if len(mz_p) < 3:
            continue
        o = np.argsort(mz_p)
        refs.append((mode, prec, mz_p[o], it_p[o], '', smi, nm, 'B'))
    except Exception:
        continue
print('source B refs', len(refs) - nA, f'{time.time() - t0:.0f}s', flush=True)
order = np.argsort([r[1] for r in refs], kind='stable')
sorted_refs = [refs[i] for i in order]
prec_array = np.array([r[1] for r in sorted_refs])


def calc_cosine(qm, qi, rm, ri, tol=0.015):
    if len(qm) == 0 or len(rm) == 0:
        return 0.0, 0
    qa, ra = np.sqrt(qi), np.sqrt(ri)
    qa = qa / (np.linalg.norm(qa) + 1e-12)
    ra = ra / (np.linalg.norm(ra) + 1e-12)
    j0 = np.searchsorted(rm, qm - tol, 'left')
    j1 = np.searchsorted(rm, qm + tol, 'right')
    pairs = [(qa[i] * ra[j], i, j) for i in range(len(qm)) for j in range(j0[i], j1[i])]
    if not pairs:
        return 0.0, 0
    pairs.sort(reverse=True)
    ui, uj, s, n = set(), set(), 0.0, 0
    for p, i, j in pairs:
        if i in ui or j in uj:
            continue
        ui.add(i); uj.add(j)
        s += p; n += 1
    return float(s), n


K_PEAKS = 4
rows = []
for k, (mid, q_list) in enumerate(queries.items()):
    best = {'all': (0.0, 0, None, '', ''), 'A': (0.0, 0, None, '', ''), 'B': (0.0, 0, None, '', '')}
    n_ref = 0
    for qq in q_list:
        tol = qq['prec'] * 10e-6 + 0.002
        lo = np.searchsorted(prec_array, qq['prec'] - tol, 'left')
        hi = np.searchsorted(prec_array, qq['prec'] + tol, 'right')
        for ri in range(lo, hi):
            ref = sorted_refs[ri]
            if ref[0] != qq['mode']:
                continue
            n_ref += 1
            cos, nmat = calc_cosine(qq['mz'], qq['it'], ref[2], ref[3])
            if nmat >= K_PEAKS:
                for b in ('all', ref[7]):
                    if cos > best[b][0]:
                        best[b] = (cos, nmat, ref[5], ref[4], ref[7])
    rec = dict(mid=mid, panel=mid[0], truth_ik14=truth[mid][0], truth_smiles=truth[mid][1], n_spec=len(q_list), n_ref_compared=n_ref)
    for b, v in best.items():
        rec.update({f'{b}_cos': v[0], f'{b}_npk': v[1], f'{b}_smiles': v[2], f'{b}_key': v[3], f'{b}_src': v[4]})
    rows.append(rec)
    if (k + 1) % 200 == 0:
        print('molecules', k + 1, '/', len(queries), f'{time.time() - t0:.0f}s', flush=True)
out = pd.DataFrame(rows)
out.to_parquet('/kaggle/working/extlib_matches.parquet', index=False)
print('done', len(out), out.groupby('panel').size().to_dict(), f'{time.time() - t0:.0f}s')
for tau in (0.80, 0.85, 0.90):
    print('TAU', tau, 'fires', out[out.all_cos >= tau].groupby('panel').size().to_dict())
