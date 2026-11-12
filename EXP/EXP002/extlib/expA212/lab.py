"""Training-free A/B entropy fallback. Prints aggregate statistics only.

See reports/expA212_prereg_2026-11-12.md. No test.parquet is read.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import time
from pathlib import Path

import ms_entropy as me
import numpy as np
import pandas as pd
import pyarrow.dataset as ds

MS2_TOL = 0.015
ENTROPY_TAU = 0.90
COSINE_TAU = 0.80
MIN_MATCHES = 4


def cosine(qm, qi, rm, ri, tol=MS2_TOL):
    """expA210/child-098 greedy square-root cosine, unchanged semantics."""
    if len(qm) == 0 or len(rm) == 0:
        return 0.0, 0
    qa, ra = np.sqrt(qi), np.sqrt(ri)
    qa = qa / (np.linalg.norm(qa) + 1e-12)
    ra = ra / (np.linalg.norm(ra) + 1e-12)
    j0 = np.searchsorted(rm, qm - tol, 'left')
    j1 = np.searchsorted(rm, qm + tol, 'right')
    pairs = [(qa[i] * ra[j], i, j) for i in range(len(qm)) for j in range(j0[i], j1[i])]
    pairs.sort(reverse=True)
    ui, uj, score, count = set(), set(), 0.0, 0
    for p, i, j in pairs:
        if i in ui or j in uj:
            continue
        ui.add(i)
        uj.add(j)
        score += p
        count += 1
    return float(score), count


def clean_entropy(mz, intensity, precursor):
    peaks = np.column_stack((mz, intensity)).astype(np.float32)
    return me.clean_spectrum(
        peaks, min_mz=0, max_mz=float(precursor) - 1.6,
        noise_threshold=0.01, min_ms2_difference_in_da=0.05,
        max_peak_num=-1, normalize_intensity=True,
    )


def matched_peaks(a, b, tol=MS2_TOL):
    """One-to-one count; cleaned peaks are spaced >2*tol within each spectrum."""
    i = j = n = 0
    while i < len(a) and j < len(b):
        delta = float(a[i, 0]) - float(b[j, 0])
        if delta < -tol:
            i += 1
        elif delta > tol:
            j += 1
        else:
            n += 1
            i += 1
            j += 1
    return n


def entropy_score(a, b):
    n = matched_peaks(a, b)
    if n < MIN_MATCHES:
        return 0.0, n
    score = float(me.calculate_entropy_similarity(a, b, ms2_tolerance_in_da=MS2_TOL, clean_spectra=False))
    if not np.isfinite(score) or not -1e-6 <= score <= 1.000001:
        raise ValueError('Invalid entropy score')
    return min(1.0, max(0.0, score)), n


def sorted_positive(mz, intensity, max_mz=None):
    mz, intensity = np.asarray(mz, dtype=np.float64), np.asarray(intensity, dtype=np.float64)
    keep = (mz > 0) & (intensity > 0)
    if max_mz is not None:
        keep &= mz <= max_mz
    mz, intensity = mz[keep], intensity[keep]
    order = np.argsort(mz)
    return mz[order], intensity[order]


def load_references(takumu: Path, massbank: Path):
    """Exactly the A/B input selection in expA210; original row index indexes arrays."""
    meta = pd.read_parquet(takumu / 'ext_meta.parquet')
    mass = pd.read_parquet(takumu / 'ext_mass.parquet')
    mz = np.load(takumu / 'ext_mz.npy', mmap_mode='r')
    it = np.load(takumu / 'ext_in.npy', mmap_mode='r')
    # The published mono_mass table is per structure, not per spectrum. The
    # original overlay only uses a row-aligned table named exact_mass.
    if 'exact_mass' in mass.columns:
        if len(mass) != len(meta):
            raise ValueError('A metadata/exact_mass alignment differs')
        meta['exact_mass'] = mass['exact_mass'].values
        meta = meta[meta.exact_mass.notna() & (meta.exact_mass > 0)]
    refs, skipped = [], {'A': 0, 'B': 0}
    for idx, row in meta.iterrows():
        try:
            m, v = sorted_positive(mz[idx], it[idx])
            if len(m) < 3:
                continue
            mode = 1 if 'pos' in str(row.get('ionization_mode', 'pos')).lower() else -1
            refs.append((mode, float(row['precursor_mz']), m, v, str(row['normalized_smiles']), 'A'))
        except (ValueError, TypeError, IndexError, KeyError):
            skipped['A'] += 1
    na = len(refs)
    mb = pd.read_parquet(massbank, columns=['smiles', 'exact_mass', 'ion_mode', 'mzs', 'intensities', 'is_casmi_subset'])
    mb = mb[(~mb.is_casmi_subset.astype(bool)) & mb.smiles.notna()]
    for row in mb.itertuples(index=False):
        try:
            m, v = sorted_positive(row.mzs, row.intensities)
            if len(m) < 3:
                continue
            mode = 1 if 'pos' in str(row.ion_mode).lower() else -1
            refs.append((mode, float(row.exact_mass) + 1.007276 * mode, m, v, str(row.smiles), 'B'))
        except (ValueError, TypeError):
            skipped['B'] += 1
    order = np.argsort([r[1] for r in refs], kind='stable')
    refs = [refs[i] for i in order]
    return refs, {'A': na, 'B': len(refs) - na, 'skipped': skipped}


def load_queries(train: Path, hold_keys: Path):
    hkeys = json.loads(hold_keys.read_text())
    if len(hkeys) != 1200:
        raise ValueError('Expected the registered 1,200 HOLD identities')
    filt = (ds.field('ingest_lib') == 'enveda-np-examples') | (
        (ds.field('ingest_lib') == 'enveda-180') & ds.field('inchikey14').isin(hkeys))
    cols = ['ingest_lib', 'inchikey14', 'normalized_smiles', 'ionization_mode',
            'precursor_mz', 'ms2_mzs', 'ms2_normalized_intensities']
    queries, truth = {}, {}
    # Bound Arrow row-group decoding on a laptop: a parallel to_table scan of
    # the peak-array columns can transiently allocate several GB before filtering.
    scanner = ds.dataset(train).scanner(columns=cols, filter=filt, batch_size=2048,
                                       batch_readahead=1, fragment_readahead=1, use_threads=False)
    for batch in scanner.to_batches():
        for r in batch.to_pandas().itertuples(index=False):
            mid = ('N:' + str(r.normalized_smiles)) if r.ingest_lib == 'enveda-np-examples' else ('H:' + str(r.inchikey14))
            prec = float(r.precursor_mz)
            m, v = sorted_positive(r.ms2_mzs, r.ms2_normalized_intensities, prec + 0.5)
            mode = 1 if 'pos' in str(r.ionization_mode).lower() else -1
            queries.setdefault(mid, []).append((mode, prec, m, v))
            truth[mid] = str(r.normalized_smiles)
    return queries, truth


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(4 * 1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[4])
    p.add_argument('--takumu', type=Path, required=True)
    p.add_argument('--massbank', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    if importlib.metadata.version('ms_entropy') != '1.5.3':
        raise RuntimeError('Use the registered ms_entropy==1.5.3')
    start = time.monotonic()
    args.out.mkdir(parents=True, exist_ok=True)
    marker = args.root / 'splits/FROZEN'
    frozen_sha = sha256(marker)
    hold_keys = args.root / 'EXP/EXP002/extlib/expA210/h_ik14.json'
    refs, ref_counts = load_references(args.takumu, args.massbank)
    print(json.dumps({'stage': 'references', 'counts': ref_counts}), flush=True)
    precursors = np.array([r[1] for r in refs])
    queries, truth = load_queries(args.root / 'data/raw/train.parquet', hold_keys)
    print(json.dumps({'stage': 'queries', 'raw_molecules': len(queries)}), flush=True)
    cleaned_refs, rows = {}, []
    empty = (0.0, 0, None, '')
    for k, (mid, qs) in enumerate(queries.items()):
        if time.monotonic() - start > 1800:
            raise TimeoutError('30-minute kill switch: no partial reading permitted')
        best_cos, best_ent = empty, empty
        for mode, prec, mz, intensity in qs:
            clean_q = clean_entropy(mz, intensity, prec)
            tolerance = prec * 10e-6 + 0.002
            lo, hi = np.searchsorted(precursors, [prec - tolerance, prec + tolerance], side='left')
            hi = np.searchsorted(precursors, prec + tolerance, side='right')
            for ri in range(lo, hi):
                ref = refs[ri]
                if mode != ref[0]:
                    continue
                c, n = cosine(mz, intensity, ref[2], ref[3])
                if n >= MIN_MATCHES and c > best_cos[0]:
                    best_cos = (c, n, ref[4], ref[5])
                if ri not in cleaned_refs:
                    cleaned_refs[ri] = clean_entropy(ref[2], ref[3], ref[1])
                e, ne = entropy_score(clean_q, cleaned_refs[ri])
                if ne >= MIN_MATCHES and e > best_ent[0]:
                    best_ent = (e, ne, ref[4], ref[5])
        rec = {'mid': mid, 'panel': mid[0], 'truth_smiles': truth[mid], 'n_spec': len(qs)}
        for name, values in [('AB', best_cos), ('ENT', best_ent)]:
            rec.update({name + '_score': values[0], name + '_npk': values[1],
                        name + '_smiles': values[2], name + '_src': values[3]})
        rows.append(rec)
        if (k + 1) % 200 == 0:
            print(json.dumps({'processed': k + 1, 'seconds': round(time.monotonic() - start, 1)}), flush=True)
    if sha256(marker) != frozen_sha:
        raise RuntimeError('Frozen marker changed externally during run')
    frame = pd.DataFrame(rows)
    frame.to_parquet(args.out / 'matches.parquet', index=False)
    summary = {
        'complete': True, 'seconds': round(time.monotonic() - start, 3),
        'raw_panel_counts': frame.groupby('panel').size().to_dict(), 'references': ref_counts,
        'frozen_sha256': frozen_sha, 'hold_keys_sha256': sha256(hold_keys),
        'lab_sha256': sha256(__file__),
        'prereg_sha256': sha256(args.root / 'reports/expA212_prereg_2026-11-12.md'),
        'input_sha256': {str(f): sha256(f) for f in [args.massbank, *[args.takumu / n for n in
            ['ext_meta.parquet', 'ext_mass.parquet', 'ext_mz.npy', 'ext_in.npy']]]},
        'packages': {n: importlib.metadata.version(n) for n in ['numpy', 'pandas', 'pyarrow', 'rdkit', 'ms_entropy']},
    }
    (args.out / 'run.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in summary.items() if k != 'input_sha256'}), flush=True)


if __name__ == '__main__':
    main()
