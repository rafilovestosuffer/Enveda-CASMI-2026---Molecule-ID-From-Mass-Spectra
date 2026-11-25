"""Own rebuild of taeyangg4/casmi26-extlib-gnps-full (the ExtLib rank-1 overlay's reference spectra) from public sources.

Why: host rule 753662 (4 + 11 Nov; 22 Nov rulings) - every intermediate needs generating code. The dataset ships per-row
provenance (source_library, source_id) and a format note but no build code. This script rebuilds every row it can from the
public records named by those ids and checks the published arrays:
  * GNPS libraries (external.gnps2.org/gnpslibrary/<LIB>.mgf): the six MULTIPLEX-SYNTHESIS-LIBRARY-ALL partitions
    (194,652 rows) and the other gnps2:<LIB> rows (2,501);
  * MassBank (github.com/MassBank/MassBank-data, last main commit before the dataset's 9 Nov 2026 build): massbank:* rows
    and ms2deepscore:* rows whose id is a MassBank accession.
Peak format (published): float32 [N, 128], m/z ascending, sqrt(intensity / max), zero padded. Several peak-selection
variants are tried (top-128 by intensity, with / without dropping peaks above the precursor or below 1 % / 0.1 % of the
base peak); each is scored and the best is used.
Selection rule (MULTIPLEX: one spectrum per InChIKey-14 and adduct): candidate rules are scored against the published
choice (lowest / highest accession, most peaks, largest TIC, largest base peak, first / last in file order).

Reading (fixed before the run): reproduced if >= 99 % of all published rows are rebuilt from the record with the same id
with identical arrays (same peak count; m/z within 2e-3; intensity within 2e-4). The selection-rule agreement is reported
(a rule matching >= 99 % of MULTIPLEX groups makes the row choice reproducible too).
Outputs: metrics.json, diff_sample.csv, ext_rebuilt.npz (our arrays for the rows we rebuilt, with their row indices).
"""
import io
import json
import os
import re
import subprocess
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

T0 = time.time()
OUT = Path(os.environ.get('OUT_DIR', 'outputs')); OUT.mkdir(parents=True, exist_ok=True)
INP = Path(os.environ.get('KAGGLE_INPUT', '/kaggle/input'))
GNPS = 'https://external.gnps2.org/gnpslibrary/{}.mgf'
MB_URL = 'https://github.com/MassBank/MassBank-data.git'
MB_CUTOFF = '2026-11-09T16:46:00Z'
WORK = Path(os.environ.get('XL_WORK', '/kaggle/temp/xl')); WORK.mkdir(parents=True, exist_ok=True)
M = {}


def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)


def find(name):
    hits = sorted(INP.rglob(name), key=lambda p: len(str(p)))
    assert hits, name
    return hits[0]


# ------------------------------------------------------------------ published dataset
meta = pd.read_parquet(find('ext_meta.parquet'))
PMZ = np.load(find('ext_mz.npy')); PIN = np.load(find('ext_in.npy'))
assert len(meta) == len(PMZ) == len(PIN), (len(meta), PMZ.shape, PIN.shape)
meta['row'] = np.arange(len(meta))
meta['grp'] = np.where(meta.source_library.str.startswith('MULTIPLEX-'), 'multiplex', meta.source_library.str.split(':').str[0])
log('published', meta.shape, meta.grp.value_counts().to_dict())
NEED = {}                                      # source_id -> list of published rows
for sid, r in zip(meta.source_id, meta.row):
    NEED.setdefault(str(sid), []).append(int(r))


# ------------------------------------------------------------------ MGF streaming parser
def iter_mgf(url):
    """Yield dicts (header fields upper-cased + 'peaks' as (n, 2) float64) from a streamed MGF."""
    req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
    with urllib.request.urlopen(req, timeout=600) as r:
        f = io.TextIOWrapper(r, encoding='utf-8', errors='replace')
        rec, pk = None, []
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line == 'BEGIN IONS':
                rec, pk = {}, []
            elif line == 'END IONS':
                if rec is not None:
                    rec['peaks'] = np.array(pk, np.float64).reshape(-1, 2)
                    yield rec
                rec = None
            elif rec is not None:
                if '=' in line and not line[0].isdigit():
                    k, v = line.split('=', 1); rec[k.strip().upper()] = v.strip()
                else:
                    p = line.split()
                    if len(p) >= 2:
                        try:
                            pk.append((float(p[0]), float(p[1])))
                        except ValueError:
                            pass


# ------------------------------------------------------------------ peak formats
def fmt(peaks, prec, variant):
    p = peaks[np.isfinite(peaks).all(1) & (peaks[:, 1] > 0)] if len(peaks) else peaks
    if len(p) and variant.get('below_prec') and np.isfinite(prec):
        p = p[p[:, 0] <= prec + variant['below_prec']]
    if len(p) and variant.get('rel_min'):
        p = p[p[:, 1] >= variant['rel_min'] * p[:, 1].max()]
    if len(p) > 128:
        keep = np.argsort(-p[:, 1], kind='stable')[:128]
        p = p[np.sort(keep)] if variant.get('keep_file_order') else p[keep]
    if len(p):
        p = p[np.argsort(p[:, 0], kind='stable')]
    mz = np.zeros(128, np.float32); it = np.zeros(128, np.float32)
    if len(p):
        mz[:len(p)] = p[:, 0]; it[:len(p)] = np.sqrt(p[:, 1] / p[:, 1].max())
    return mz, it


VARIANTS = {'top128': {}, 'top128_belowprec': {'below_prec': 0.5}, 'top128_rel1pct': {'rel_min': 0.01},
            'top128_rel01pct': {'rel_min': 0.001}, 'top128_belowprec_rel1pct': {'below_prec': 0.5, 'rel_min': 0.01}}


def same(row, mz, it):
    a, b = PMZ[row], PIN[row]
    na, nb = int((a > 0).sum()), int((mz > 0).sum())
    return na == nb and np.allclose(a[:na], mz[:nb], atol=2e-3) and np.allclose(b[:na], it[:nb], atol=2e-4)


REB = {}                                       # row -> (peaks (n,2), precursor)


def take(sid, rec_peaks, prec):
    for r in NEED.get(sid, []):
        REB[r] = (rec_peaks, prec)


# ------------------------------------------------------------------ GNPS libraries
ALLM = []                                      # MULTIPLEX metadata of every spectrum (selection-rule check)
gn_libs = sorted(set(meta.source_library[meta.source_library.str.startswith('MULTIPLEX-')]))
gn_libs += sorted(set(s.split(':', 1)[1] for s in meta.source_library if s.startswith('gnps2:')))
if os.environ.get('XL_LIBS'):                 # local test only: a subset of libraries
    gn_libs = [l for l in gn_libs if l in os.environ['XL_LIBS'].split(',')]
LIBSTAT = {}
for lib in gn_libs:
    t = time.time(); n = hit = 0; mult = lib.startswith('MULTIPLEX-')
    try:
        for k, rec in enumerate(iter_mgf(GNPS.format(lib))):
            n += 1; sid = rec.get('SPECTRUMID', '')
            prec = float(rec.get('PEPMASS', 'nan').split()[0]) if rec.get('PEPMASS') else np.nan
            if mult:
                pk = rec['peaks']
                ALLM.append((sid, lib, k, rec.get('NAME', ''), rec.get('SMILES', ''), rec.get('INCHI', ''), rec.get('IONMODE', ''),
                             prec, len(pk), float(pk[:, 1].sum()) if len(pk) else 0.0, float(pk[:, 1].max()) if len(pk) else 0.0))
            if sid in NEED:
                hit += 1; take(sid, rec['peaks'], prec)
        LIBSTAT[lib] = dict(spectra=n, needed_found=hit, seconds=round(time.time() - t, 1))
    except Exception as e:
        LIBSTAT[lib] = dict(error=repr(e)[:300], spectra=n, needed_found=hit)
    log('GNPS', lib, LIBSTAT[lib])
M['gnps_libraries'] = LIBSTAT


# ------------------------------------------------------------------ MassBank
def sh(*cmd, cwd=None):
    r = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'{cmd}: {r.stderr[-1500:]}')
    return r.stdout


def mb_parse(text):
    acc, prec, pk, inp = None, np.nan, [], False
    for line in text.splitlines():
        if line.startswith('//'):
            break
        if inp:
            if line.startswith('  '):
                p = line.split()
                try:
                    pk.append((float(p[0]), float(p[1])))
                except (ValueError, IndexError):
                    pass
                continue
            inp = False
        if line.startswith('ACCESSION: '):
            acc = line[11:].strip()
        elif line.startswith('MS$FOCUSED_ION: PRECURSOR_M/Z '):
            try:
                prec = float(line.split()[-1])
            except ValueError:
                pass
        elif line.startswith('PK$PEAK:'):
            inp = True
    return acc, prec, np.array(pk, np.float64).reshape(-1, 2)


mb_ids = sorted(s for s in NEED if s.startswith('MSBNK-'))
if os.environ.get('XL_SKIP_MB'):              # local test only
    mb_ids = []
try:
    assert mb_ids, 'no MassBank ids (skipped)'
    repo = WORK / 'massbank-data'
    if not repo.exists():
        sh('git', 'clone', '--quiet', '--shallow-since=2026-06-01', '--no-single-branch', MB_URL, str(repo))
    c = ''
    for ref in ('origin/main', 'origin/HEAD', 'HEAD'):
        try:
            c = sh('git', 'rev-list', '-1', f'--before={MB_CUTOFF}', ref, cwd=repo).strip()
        except RuntimeError:
            c = ''
        if c:
            break
    assert c, 'no MassBank commit before the cutoff'
    sh('git', 'checkout', '--quiet', '--force', c, cwd=repo)
    files = {f.stem: f for f in repo.rglob('MSBNK-*.txt')}
    found = 0
    for sid in mb_ids:
        f = files.get(sid)
        if f is None:
            continue
        acc, prec, pk = mb_parse(f.read_text(encoding='utf-8', errors='replace'))
        if acc == sid:
            found += 1; take(sid, pk, prec)
    M['massbank'] = dict(commit=c, ids_needed=len(mb_ids), found=found)
except Exception as e:
    M['massbank'] = dict(error=repr(e)[:300])
log('MassBank', M['massbank'])

# ------------------------------------------------------------------ compare per variant
rows = sorted(REB)
VS = {}
for name, v in VARIANTS.items():
    ok = sum(same(r, *fmt(REB[r][0], REB[r][1], v)) for r in rows)
    VS[name] = dict(identical=int(ok), of_rebuilt=ok / max(len(rows), 1), of_published=ok / len(meta))
    log('variant', name, VS[name])
best = max(VS, key=lambda k: VS[k]['identical'])
M['variants'] = VS; M['best_variant'] = best
okrows, diffs = [], []
arr_mz = np.zeros((len(rows), 128), np.float32); arr_in = np.zeros((len(rows), 128), np.float32)
for i, r in enumerate(rows):
    mz, it = fmt(REB[r][0], REB[r][1], VARIANTS[best]); arr_mz[i] = mz; arr_in[i] = it
    if same(r, mz, it):
        okrows.append(r)
    elif len(diffs) < 200:
        diffs.append(dict(row=r, source_library=meta.source_library[r], source_id=meta.source_id[r], pub_n=int((PMZ[r] > 0).sum()),
                          our_n=int((mz > 0).sum()), raw_n=len(REB[r][0])))
okset = set(okrows)
by = meta.assign(rebuilt=meta.row.isin(REB), identical=meta.row.isin(okset)).groupby('grp')[['rebuilt', 'identical']].agg(['sum', 'size'])
M['by_group'] = {g: dict(rows=int(by.loc[g, ('rebuilt', 'size')]), rebuilt=int(by.loc[g, ('rebuilt', 'sum')]),
                         identical=int(by.loc[g, ('identical', 'sum')])) for g in by.index}
M['identical_rows'] = len(okrows); M['identical_of_published'] = len(okrows) / len(meta)
M['reproduced'] = bool(M['identical_of_published'] >= 0.99)
log('identical', len(okrows), 'of', len(meta), round(M['identical_of_published'], 4), M['by_group'])

# ------------------------------------------------------------------ MULTIPLEX selection rule
try:
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    A = pd.DataFrame(ALLM, columns=['sid', 'lib', 'k', 'name', 'smiles', 'inchi', 'mode', 'prec', 'npk', 'tic', 'bmax'])
    A['adduct_raw'] = A.name.str.extract(r'\)\s*(\S+)\s*$')[0]
    A['adduct'] = '[' + A.adduct_raw.fillna('') + ']' + np.where(A['mode'].str.lower().str.startswith('neg'), '-', '+')
    ik = {}

    def k14(inchi, smi):
        key = (inchi, smi)
        if key not in ik:
            v = None
            if inchi and inchi.startswith('InChI='):
                try:
                    v = Chem.InchiToInchiKey(inchi)
                except Exception:
                    v = None
            if not v and smi:
                m = Chem.MolFromSmiles(smi); v = Chem.MolToInchiKey(m) if m is not None else None
            ik[key] = v[:14] if v else None
        return ik[key]
    A['ik14'] = [k14(a, b) for a, b in zip(A.inchi, A.smiles)]
    A['idn'] = A.sid.str.extract(r'(\d+)')[0].astype(float)
    A['order'] = np.arange(len(A))
    pm = meta[meta.grp == 'multiplex'][['source_id', 'inchikey14', 'adduct']].rename(columns={'source_id': 'sid'})
    chosen = set(pm.sid)
    A['chosen'] = A.sid.isin(chosen)
    J = pm.merge(A[['sid', 'ik14', 'adduct']], on='sid', how='left', suffixes=('_pub', '_ours'))
    sel = dict(multiplex_spectra=len(A), multiplex_chosen_found=int(A.chosen.sum()),
               ik14_agree=float((J.inchikey14 == J.ik14).mean()), adduct_agree=float((J.adduct_pub == J.adduct_ours).mean()))
    G = A.dropna(subset=['ik14']).groupby(['ik14', 'adduct'])
    sel['groups'] = int(G.ngroups); sel['groups_with_chosen'] = int(G.chosen.any().sum())
    rules = {'min_id': ('idn', True), 'max_id': ('idn', False), 'max_peaks': ('npk', False), 'max_tic': ('tic', False),
             'max_basepeak': ('bmax', False), 'first_in_file': ('order', True), 'last_in_file': ('order', False)}
    Gc = A[A.ik14.notna()].copy()
    gk = Gc.groupby(['ik14', 'adduct'])
    has = gk.chosen.transform('any')
    Gc = Gc[has]
    for rn, (col, asc) in rules.items():
        pick = Gc.sort_values([col, 'order'], ascending=[asc, True]).groupby(['ik14', 'adduct']).head(1)
        sel[rn] = float(pick.chosen.mean())
    multi = Gc.groupby(['ik14', 'adduct']).size()
    sel['groups_with_more_than_one_spectrum'] = int((multi > 1).sum())
    gg = A[A.ik14.notna()].groupby(['ik14', 'adduct']).agg(chosen=('chosen', 'any'), n=('sid', 'size'), npk=('npk', 'max'),
                                                          lib=('lib', 'first'), name=('name', 'first')).reset_index()
    nc = gg[~gg.chosen]
    sel['unchosen_groups'] = int(len(nc))
    sel['unchosen_adducts'] = nc.adduct.value_counts().head(12).to_dict()
    sel['chosen_adducts'] = gg[gg.chosen].adduct.value_counts().head(12).to_dict()
    sel['unchosen_max_peaks_quantiles'] = nc.npk.quantile([0.1, 0.5, 0.9]).tolist()
    sel['chosen_max_peaks_quantiles'] = gg[gg.chosen].npk.quantile([0.1, 0.5, 0.9]).tolist()
    sel['unchosen_isobaric_note'] = nc.name.str.extract(r'isobaric peaks: (\d+)')[0].value_counts().head(5).to_dict()
    sel['chosen_isobaric_note'] = gg[gg.chosen].name.str.extract(r'isobaric peaks: (\d+)')[0].value_counts().head(5).to_dict()
    sel['unchosen_isomers_note'] = nc.name.str.extract(r'known isomers: (\d+)')[0].value_counts().head(5).to_dict()
    sel['chosen_isomers_note'] = gg[gg.chosen].name.str.extract(r'known isomers: (\d+)')[0].value_counts().head(5).to_dict()
    nc.head(300).to_csv(OUT / 'unchosen_groups_sample.csv', index=False)
    M['selection'] = sel
    log('selection', sel)
except Exception as e:
    M['selection'] = dict(error=repr(e)[:300])
    log('selection failed', repr(e))

np.savez_compressed(OUT / 'ext_rebuilt.npz', rows=np.array(rows, np.int64), mz=arr_mz, it=arr_in)
pd.DataFrame(diffs).to_csv(OUT / 'diff_sample.csv', index=False)
M['wall_s'] = round(time.time() - T0, 1)
(OUT / 'metrics.json').write_text(json.dumps(M, indent=1, default=str))
log('DONE reproduced', M['reproduced'])
