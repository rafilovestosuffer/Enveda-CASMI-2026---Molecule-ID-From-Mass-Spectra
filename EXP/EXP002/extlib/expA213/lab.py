# expA213 (reports/expA213_prereg_2026-11-13.md): MSnLib as ExtLib source D (fallback). Derived from expA210 lab.py; only the
# source-C loader is replaced by the MSnLib loader (internet on). Output columns keep the C_ prefix (C = source D here).
# Kaggle CPU, internet off. Matching code = expA196 lab_body.py (worktree claude/deep-research-gold-0d691a), verbatim for
# sources A (takumu) and B (MassBank harmonized); source C added with its recorded precursor m/z.
# Output: $OUT_DIR/extlib213_matches.parquet — per molecule the best K >= 4 match for AB, A, B, C; plus coverage flags.
import os, glob, time, json
import numpy as np, pandas as pd
import pyarrow.dataset as ds
t0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT_DIR', 'outputs'); os.makedirs(OUT, exist_ok=True)
H_KEYS = json.load(open(os.path.join(HERE, 'h_ik14.json')))
assert len(H_KEYS) == 1200
inp = '/kaggle/input'
tr_path = sorted(glob.glob(inp + '/**/train.parquet', recursive=True), key=len)[0]
print('train', tr_path, flush=True)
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
# ---- source A: takumuhata/casmi26-extlib (verbatim expA196) ----
meta_hits = sorted(glob.glob(inp + '/**/ext_meta.parquet', recursive=True), key=len)
mz_hits = sorted(glob.glob(inp + '/**/ext_mz.npy', recursive=True), key=len)
in_hits = sorted(glob.glob(inp + '/**/ext_in.npy', recursive=True), key=len)
mass_hits = sorted(glob.glob(inp + '/**/ext_mass.parquet', recursive=True), key=len)
meta_df = pd.read_parquet(meta_hits[0])
mz_all = np.load(mz_hits[0], mmap_mode='r')
in_all = np.load(in_hits[0], mmap_mode='r')
mass_df = pd.read_parquet(mass_hits[0]) if mass_hits else None
if mass_df is not None and 'exact_mass' in mass_df.columns:
    meta_df['exact_mass'] = mass_df['exact_mass'].values
    meta_df = meta_df[meta_df['exact_mass'].notna() & (meta_df['exact_mass'] > 0)].copy()
A_keys = set(meta_df['inchikey14'].astype(str)) if 'inchikey14' in meta_df.columns else set()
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
# ---- source B: MassBank harmonized (verbatim expA196) ----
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
nB = len(refs) - nA
print('source B refs', nB, f'{time.time() - t0:.0f}s', flush=True)
# ---- source D (expA213): MSnLib MS2 libraries, Zenodo 11163380 (CC BY 4.0), downloaded here; columns keep the C_ prefix ----
import urllib.request
ZEN = 'https://zenodo.org/api/records/11163380'
rec = json.load(urllib.request.urlopen(ZEN, timeout=120))
links = {f['key']: f['links']['self'] for f in rec['files']}
print('zenodo record version id', rec['id'], flush=True)
files = sorted(k for k in links if k.endswith('_ms2.mgf'))
assert len(files) == 18, files
os.makedirs('msnlib', exist_ok=True)
C_keys, c_skip, c_src = set(), 0, {}
for fn in files:
    p = os.path.join('msnlib', fn)
    if not os.path.exists(p):
        urllib.request.urlretrieve(links[fn], p)
    lib = fn.split('_', 1)[1].replace('_ms2.mgf', '')
    cur, mzs, its = {}, [], []
    for line in open(p, encoding='utf-8', errors='replace'):
        line = line.strip()
        if line == 'BEGIN IONS':
            cur, mzs, its = {}, [], []
        elif line == 'END IONS':
            try:
                s_ = cur.get('IONMODE', '').lower()
                mode = 1 if s_.startswith('p') else -1
                prec = float(cur['PEPMASS'].split()[0])
                smi = cur.get('SMILES', '')
                ik = cur.get('INCHIAUX', '')[:14]
                mz_p, it_p = np.asarray(mzs, dtype=np.float64), np.asarray(its, dtype=np.float64)
                mask = (mz_p > 0) & (it_p > 0)
                mz_p, it_p = mz_p[mask], it_p[mask]
                if len(mz_p) < 3 or not np.isfinite(prec) or not smi or s_ == '':
                    c_skip += 1
                    continue
                o = np.argsort(mz_p)
                nm = float(cur.get('EXACTMASS', 'nan'))
                refs.append((mode, prec, mz_p[o], it_p[o], ik, smi, nm, 'C:' + lib))
                C_keys.add(ik); c_src[lib] = c_src.get(lib, 0) + 1
            except Exception:
                c_skip += 1
        elif line and (line[0].isdigit()):
            parts = line.split()
            if len(parts) >= 2:
                mzs.append(float(parts[0])); its.append(float(parts[1]))
        elif '=' in line:
            k, v = line.split('=', 1); cur[k] = v
    print('D file', fn, f'{time.time() - t0:.0f}s', flush=True)
nC = len(refs) - nA - nB
print('source D (MSnLib) refs', nC, 'skipped', c_skip, 'by lib', json.dumps(c_src), f'{time.time() - t0:.0f}s', flush=True)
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
EMPTY = (0.0, 0, None, '', '')
rows = []
for k, (mid, q_list) in enumerate(queries.items()):
    best = {b: EMPTY for b in ('AB', 'A', 'B', 'C', 'all')}
    n_ref = {'AB': 0, 'C': 0}
    for qq in q_list:
        tol = qq['prec'] * 10e-6 + 0.002
        lo = np.searchsorted(prec_array, qq['prec'] - tol, 'left')
        hi = np.searchsorted(prec_array, qq['prec'] + tol, 'right')
        for ri in range(lo, hi):
            ref = sorted_refs[ri]
            if ref[0] != qq['mode']:
                continue
            src = ref[7]
            grp = 'C' if src.startswith('C:') else src
            n_ref['C' if grp == 'C' else 'AB'] += 1
            cos, nmat = calc_cosine(qq['mz'], qq['it'], ref[2], ref[3])
            if nmat >= K_PEAKS:
                for b in (('all', 'C') if grp == 'C' else ('all', 'AB', grp)):
                    if cos > best[b][0]:
                        best[b] = (cos, nmat, ref[5], ref[4], src)
    ik = truth[mid][0]
    rec = dict(mid=mid, panel=mid[0], truth_ik14=ik, truth_smiles=truth[mid][1], n_spec=len(q_list),
               n_ref_AB=n_ref['AB'], n_ref_C=n_ref['C'], truth_in_A=ik in A_keys, truth_in_C=ik in C_keys)
    for b, v in best.items():
        rec.update({f'{b}_cos': v[0], f'{b}_npk': v[1], f'{b}_smiles': v[2], f'{b}_key': v[3], f'{b}_src': v[4]})
    rows.append(rec)
    if (k + 1) % 200 == 0:
        print('molecules', k + 1, '/', len(queries), f'{time.time() - t0:.0f}s', flush=True)
out = pd.DataFrame(rows)
out.to_parquet(os.path.join(OUT, 'extlib213_matches.parquet'), index=False)
summ = dict(refs=dict(A=nA, B=nB, C=nC), seconds=round(time.time() - t0, 1),
            molecules=out.groupby('panel').size().to_dict(),
            AB_fires_080=out[out.AB_cos >= 0.80].groupby('panel').size().to_dict(),
            C_fallback_fires_080=out[(out.AB_cos < 0.80) & (out.C_cos >= 0.80)].groupby('panel').size().to_dict(),
            truth_in_A=out.groupby('panel').truth_in_A.sum().astype(int).to_dict(),
            truth_in_C=out.groupby('panel').truth_in_C.sum().astype(int).to_dict())
json.dump(summ, open(os.path.join(OUT, 'metrics.json'), 'w'), indent=1)
print(json.dumps(summ), flush=True)
