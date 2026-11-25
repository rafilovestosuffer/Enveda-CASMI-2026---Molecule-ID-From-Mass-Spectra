"""Own rebuild of samartalwar/casmi-2026-spectral-library-massbankharmonized from the public MassBank-data repository.

Why: the host rule (753662, 4 + 11 Nov; 22 Nov rulings) asks for generating code for every intermediate. The dataset
ships a written build recipe but no code. This script is that code: it clones MassBank-data, takes the repository
state at the dataset's build date (17 Sep 2026, the creation time of spectra.parquet), parses every record with the
documented steps (parse flat files, RDKit-canonical SMILES + InChIKey, drop unparseable structures, drop CC-*-ND
licences) and compares the result record by record (spectrum_id = MassBank ACCESSION) with the published parquet.

Reading (fixed before the run): the dataset counts as reproduced by our code if >= 99 % of its rows have a rebuilt row
with the same accession, precursor m/z (|d| < 1e-4), adduct, ion mode and identical peak list (m/z and intensity
arrays equal within 1e-6 relative). Structure keys (InChIKey first block) are reported, not gated (RDKit versions may
differ). Several candidate repository states are tried (last main commit before the cutoff, release tags before it);
the best one is reported with its commit hash.

Outputs (./outputs or $OUT_DIR): metrics.json, diff_sample.csv (up to 200 non-matching rows with the reason),
massbank_rebuilt.parquet (our build at the best state, same columns as the published file where they exist).
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

T0 = time.time()
OUT = Path(os.environ.get('OUT_DIR', 'outputs'))
OUT.mkdir(parents=True, exist_ok=True)
INP = Path(os.environ.get('KAGGLE_INPUT', '/kaggle/input'))
REPO_URL = 'https://github.com/MassBank/MassBank-data.git'
CUTOFF = '2026-09-17T21:16:22Z'          # creation time of the published spectra.parquet
WORK = Path(os.environ.get('MB_WORK', '/kaggle/temp/massbank-data'))
M = {}


def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)


def sh(*cmd, cwd=None):
    r = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f'{cmd}: {r.stderr[-2000:]}')
    return r.stdout


def find_published():
    hits = sorted(INP.rglob('spectra.parquet'))
    hits = [h for h in hits if 'massbank' in str(h).lower()] or hits
    assert hits, 'published spectra.parquet not attached'
    return hits[0]


# ---------------------------------------------------------------- MassBank flat-file parser
def parse_record(text):
    """One MassBank record -> dict (None if no accession). Peaks: list of (mz, int, relint)."""
    d = {'names': [], 'ms': {}, 'fi': {}, 'chrom': {}, 'link': {}, 'peaks': []}
    in_peaks = False
    for line in text.splitlines():
        if line.startswith('//'):
            break
        if in_peaks:
            if line.startswith('  '):
                p = line.split()
                if len(p) >= 2:
                    try:
                        mz = float(p[0]); it = float(p[1]); ri = float(p[2]) if len(p) > 2 else np.nan
                    except ValueError:
                        continue
                    d['peaks'].append((mz, it, ri))
                continue
            in_peaks = False
        if line.startswith('  '):
            continue                                   # continuation lines of other multi-line tags (annotations)
        if ': ' not in line:
            if line.startswith('PK$PEAK:'):
                in_peaks = True
            continue
        tag, val = line.split(': ', 1)
        val = val.strip()
        if tag == 'PK$PEAK':
            in_peaks = True
        elif tag == 'CH$NAME':
            d['names'].append(val)
        elif tag == 'AC$MASS_SPECTROMETRY':
            k, _, v = val.partition(' '); d['ms'].setdefault(k, v.strip())
        elif tag == 'MS$FOCUSED_ION':
            k, _, v = val.partition(' '); d['fi'].setdefault(k, v.strip())
        elif tag == 'AC$CHROMATOGRAPHY':
            k, _, v = val.partition(' '); d['chrom'].setdefault(k, v.strip())
        elif tag == 'CH$LINK':
            k, _, v = val.partition(' '); d['link'].setdefault(k, v.strip())
        else:
            d.setdefault(tag, val)                     # first occurrence wins
    return d if d.get('ACCESSION') else None


def to_float(x):
    if x is None:
        return np.nan
    m = re.search(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?', str(x))
    return float(m.group(0)) if m else np.nan


def rt_minutes(v):
    if not v:
        return np.nan
    x = to_float(v)
    s = str(v).lower()
    if np.isnan(x):
        return np.nan
    if ' sec' in s or s.endswith('s') and 'min' not in s:
        return x / 60.0
    return x


def build(repo):
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog('rdApp.*')
    rows, n_files, n_nd, n_bad_smiles, n_noacc = [], 0, 0, 0, 0
    canon = {}
    for f in sorted(repo.rglob('*.txt')):
        if not f.name.startswith('MSBNK-'):
            continue
        n_files += 1
        try:
            d = parse_record(f.read_text(encoding='utf-8', errors='replace'))
        except Exception:
            d = None
        if d is None:
            n_noacc += 1
            continue
        lic = d.get('LICENSE', '')
        if re.search(r'\bND\b|-ND', lic.upper()):
            n_nd += 1
            continue
        smi = d.get('CH$SMILES', '')
        if smi not in canon:
            m = Chem.MolFromSmiles(smi) if smi and smi.upper() not in ('N/A', 'NA') else None
            canon[smi] = (Chem.MolToSmiles(m), Chem.MolToInchiKey(m)) if m is not None else None
        c = canon[smi]
        if c is None or not c[1]:
            n_bad_smiles += 1
            continue
        pk = d['peaks']
        acc = d['ACCESSION']
        rows.append(dict(
            spectrum_id=acc, source='MassBank', source_institution=f.parent.name,
            name=d['names'][0] if d['names'] else None, smiles=c[0], inchikey=c[1],
            formula=d.get('CH$FORMULA'), exact_mass=to_float(d.get('CH$EXACT_MASS')),
            precursor_mz=to_float(d['fi'].get('PRECURSOR_M/Z')), adduct=d['fi'].get('PRECURSOR_TYPE'),
            ion_mode=d['ms'].get('ION_MODE'), ms_type=d['ms'].get('MS_TYPE'),
            instrument_type=d.get('AC$INSTRUMENT_TYPE'), collision_energy=d['ms'].get('COLLISION_ENERGY'),
            resolution=to_float(d['ms'].get('RESOLUTION')), retention_time_min=rt_minutes(d['chrom'].get('RETENTION_TIME')),
            num_peaks=len(pk), license=lic or None, authors=d.get('AUTHORS'), publication=d.get('PUBLICATION'),
            copyright=d.get('COPYRIGHT'), is_casmi_subset='CASMI' in acc.upper(),
            mzs=np.array([p[0] for p in pk], np.float64), intensities=np.array([p[1] for p in pk], np.float64),
            rel_intensities=np.array([p[2] for p in pk], np.float64)))
    stats = dict(files=n_files, no_accession=n_noacc, nd_dropped=n_nd, unparseable_dropped=n_bad_smiles, rows=len(rows))
    return pd.DataFrame(rows), stats


# ---------------------------------------------------------------- comparison
def arr(x):
    return np.asarray(x if x is not None else [], np.float64)


def compare(ours, pub, mz_col, int_col):
    o = ours.drop_duplicates('spectrum_id').set_index('spectrum_id')
    p = pub.drop_duplicates('spectrum_id').set_index('spectrum_id')
    common = p.index.intersection(o.index)
    res = dict(published=len(p), rebuilt=len(o), common=len(common), only_published=int(len(p.index.difference(o.index))),
               only_rebuilt=int(len(o.index.difference(p.index))))
    ok_prec = ok_add = ok_mode = ok_peaks = ok_ik14 = full = 0
    diffs = []
    po, oo = p.loc[common], o.loc[common]
    for sid in common:
        a, b = po.loc[sid], oo.loc[sid]
        r = []
        e_prec = (np.isnan(a.precursor_mz) and np.isnan(b.precursor_mz)) or abs(float(a.precursor_mz) - float(b.precursor_mz)) < 1e-4
        e_add = str(a.adduct) == str(b.adduct)
        e_mode = str(a.ion_mode).lower() == str(b.ion_mode).lower()
        am, ai = arr(a[mz_col]), arr(a[int_col])
        bm = arr(b.mzs)
        bi = arr(b.intensities) if 'rel' not in int_col else arr(b.rel_intensities)
        e_pk = len(am) == len(bm) and np.allclose(am, bm, rtol=1e-6, atol=1e-9)
        if e_pk:
            e_pk = (len(ai) == len(bi) and np.allclose(ai, bi, rtol=1e-6, atol=1e-9)) or \
                   (len(ai) == len(bi) and len(ai) and np.allclose(ai / max(ai.max(), 1e-12), bi / max(bi.max(), 1e-12), rtol=1e-5))
        e_ik = str(a.inchikey)[:14] == str(b.inchikey)[:14]
        ok_prec += e_prec; ok_add += e_add; ok_mode += e_mode; ok_peaks += e_pk; ok_ik14 += e_ik
        if e_prec and e_add and e_mode and e_pk:
            full += 1
        else:
            for k, v in (('precursor', e_prec), ('adduct', e_add), ('ion_mode', e_mode), ('peaks', e_pk)):
                if not v:
                    r.append(k)
            if len(diffs) < 200:
                diffs.append(dict(spectrum_id=sid, reasons='|'.join(r), pub_prec=a.precursor_mz, our_prec=b.precursor_mz,
                                  pub_adduct=a.adduct, our_adduct=b.adduct, pub_n=len(am), our_n=len(bm)))
    n = max(len(common), 1)
    res.update(eq_precursor=ok_prec / n, eq_adduct=ok_add / n, eq_ion_mode=ok_mode / n, eq_peaks=ok_peaks / n,
               eq_inchikey14=ok_ik14 / n, full_match=int(full), full_match_of_published=full / max(len(p), 1))
    only_pub = list(p.index.difference(o.index))[:50]
    return res, diffs, only_pub


def main():
    pub_path = find_published()
    pub = pd.read_parquet(pub_path)
    log('published', pub_path, pub.shape, list(pub.columns))
    M['published_columns'] = list(pub.columns)
    mz_col = next(c for c in ('mzs', 'mz', 'peaks_mz', 'mz_array') if c in pub.columns)
    int_cands = [c for c in ('intensities', 'intensity', 'peaks_intensity', 'intensity_array', 'rel_intensities') if c in pub.columns]
    assert int_cands, 'no intensity column'
    if not WORK.exists():
        WORK.parent.mkdir(parents=True, exist_ok=True)
        log('cloning', REPO_URL)
        sh('git', 'clone', '--quiet', '--shallow-since=2025-06-01', '--no-single-branch', REPO_URL, str(WORK))
    sh('git', 'fetch', '--quiet', '--tags', cwd=WORK)
    cands = []
    for br in ('origin/main', 'origin/dev'):
        try:
            c = sh('git', 'rev-list', '-1', f'--before={CUTOFF}', br, cwd=WORK).strip()
            if c:
                cands.append((br, c))
        except RuntimeError as e:
            log('no branch', br, str(e)[:200])
    tags = sh('git', 'for-each-ref', '--sort=-creatordate', '--format=%(refname:short) %(creatordate:iso-strict)', 'refs/tags', cwd=WORK).split('\n')
    for t in tags:
        if not t.strip():
            continue
        name, date = t.split()[0], t.split()[1]
        if date <= CUTOFF.replace('Z', '+00:00'):
            cands.append((f'tag {name}', sh('git', 'rev-list', '-1', name, cwd=WORK).strip()))
            if sum(1 for x in cands if x[0].startswith('tag')) >= 2:
                break
    seen, results, best = set(), [], None
    for label, commit in cands:
        if commit in seen:
            continue
        seen.add(commit)
        sh('git', 'checkout', '--quiet', '--force', commit, cwd=WORK)
        date = sh('git', 'show', '-s', '--format=%cI', commit, cwd=WORK).strip()
        ours, stats = build(WORK)
        log(label, commit[:10], date, stats)
        for ic in int_cands:
            res, diffs, only_pub = compare(ours, pub, mz_col, ic)
            res.update(label=label, commit=commit, commit_date=date, int_col=ic, build=stats)
            log(json.dumps({k: res[k] for k in ('label', 'int_col', 'common', 'only_published', 'only_rebuilt', 'eq_peaks', 'full_match_of_published')}))
            results.append(res)
            if best is None or res['full_match_of_published'] > best[0]['full_match_of_published']:
                best = (res, diffs, only_pub, ours)
    assert best is not None, 'no candidate repository state'
    res, diffs, only_pub, ours = best
    M.update(cutoff=CUTOFF, candidates=results, best=res, only_published_sample=only_pub,
             reproduced=bool(res['full_match_of_published'] >= 0.99), wall_s=round(time.time() - T0, 1))
    pd.DataFrame(diffs).to_csv(OUT / 'diff_sample.csv', index=False)
    ours.to_parquet(OUT / 'massbank_rebuilt.parquet', index=False)
    (OUT / 'metrics.json').write_text(json.dumps(M, indent=1, default=str))
    log('DONE reproduced', M['reproduced'], 'full match', round(res['full_match_of_published'], 4))


if __name__ == '__main__':
    main()
