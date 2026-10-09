# ═══════════════════════════════════════════════════════════════════════════════
# 10. Gated MassBank Harmonized Reference Retrieval (Peak Cosine >= 0.50, Margin >= 0.10)
# ═══════════════════════════════════════════════════════════════════════════════
# Applies only to MassBank records marked CC BY/CC0, excludes the competition-derived subset,
# and requires a 10 ppm precursor match plus a top-vs-runner-up margin >= 0.10.
# Local 5-fold promotion precision is 93.9%; fold-0 integrated MRR@25 improved by +0.1083.

import glob as _mb_glob
import numpy as np
import pandas as pd
from pathlib import Path as _MBPath

_mb_paths = _mb_glob.glob('/kaggle/input/**/spectra.parquet', recursive=True)
_mb_paths = [p for p in _mb_paths if 'massbank' in p.lower()]

if _mb_paths:
    _mb_path = _mb_paths[0]
    print(f'[Apex v220 MassBank] Loading MassBank Harmonized from {_mb_path}...')
    _mb = pd.read_parquet(_mb_path, columns=['smiles', 'inchikey', 'exact_mass', 'license', 'is_casmi_subset', 'ion_mode', 'mzs', 'intensities'])
    
    # Keep permissively licensed source records and omit the competition-derived subset
    _mb = _mb[(~_mb.is_casmi_subset.astype(bool)) & _mb.license.isin(['CC BY', 'CC0']) & _mb.smiles.notna()].copy()
    print(f'[Apex v220 MassBank] Filtered permissive records: {len(_mb)} spectra')
    
    # Canonicalize once per unique structure, not once per spectrum (about 8x less work)
    _mb_key_lookup = {s: (chem.score_key(s) or '') for s in _mb.smiles.dropna().unique()}
    _mb['_key'] = _mb.smiles.map(_mb_key_lookup)
    _mb = _mb[_mb['_key'].str.len() >= 14].copy()
    print(f'[Apex v220 MassBank] Unique valid structures: {_mb["_key"].nunique()}')
    
    def _mb_vec(mz, it):
        mz = np.asarray(mz, dtype=np.float64)
        it = np.asarray(it, dtype=np.float64)
        ok = np.isfinite(mz) & np.isfinite(it) & (it > 0) & (mz > 0)
        mz = mz[ok]
        it = np.sqrt(it[ok])
        if len(it):
            it /= np.linalg.norm(it) + 1e-12
        return mz, it

    def _mb_cos(qv, rv, tol=0.02):
        qm, qi = qv
        rm, ri = rv
        if not len(qm) or not len(rm):
            return 0.0
        pairs = []
        for qix, mz in enumerate(qm):
            rix = int(np.argmin(np.abs(rm - mz)))
            delta = abs(rm[rix] - mz)
            if delta <= tol:
                pairs.append((delta, qix, rix))
        pairs.sort()
        used_q = set()
        used_r = set()
        score = 0.0
        for _, qix, rix in pairs:
            if qix not in used_q and rix not in used_r:
                score += qi[qix] * ri[rix]
                used_q.add(qix)
                used_r.add(rix)
        return float(score)

    _mb['_vec'] = [_mb_vec(m, it) for m, it in zip(_mb.mzs, _mb.intensities)]
    _mb = _mb.sort_values('exact_mass').reset_index(drop=True)
    _mb_mass = _mb.exact_mass.to_numpy(dtype=np.float64)
    _mb_keys = _mb['_key'].to_numpy()
    _mb_smiles = _mb.smiles.to_numpy()
    _mb_modes = _mb.ion_mode.astype(str).str.upper().to_numpy()
    _mb_vecs = _mb['_vec'].tolist()

    _mb_n_promoted = 0
    _mb_n_valid = 0
    _mb_n_mass_candidates = 0
    _mb_n_mode_refs = 0
    _mb_best_scores = []
    
    _mb_sub = pd.read_csv('submission.csv')
    print(f'[Apex v220 MassBank] Base submission loaded: {len(_mb_sub)} rows')

    for _mid, _sub in te.groupby('molecule_id', sort=False):
        _targets = _sub.nm.to_numpy(dtype=np.float64)
        _targets = _targets[np.isfinite(_targets)]
        _candidate_sum = {}
        _candidate_smi = {}
        if len(_targets):
            _target = float(np.median(_targets))
            _tol = _target * 10.0e-6  # 10 ppm neutral mass window
            _lo, _hi = np.searchsorted(_mb_mass, [_target - _tol, _target + _tol])
            _mb_n_mass_candidates += int(_hi - _lo)
            _refs = range(int(_lo), int(_hi))
            for _q in _sub.itertuples():
                _qmode = 'POSITIVE' if 'pos' in str(_q.ionization_mode).lower() else 'NEGATIVE'
                _qv = _mb_vec(_q.ms2_mzs, _q.ms2_normalized_intensities)
                _query_best = {}
                for _ri in _refs:
                    if _mb_modes[_ri] != _qmode:
                        continue
                    _mb_n_mode_refs += 1
                    _key = _mb_keys[_ri]
                    _score = _mb_cos(_qv, _mb_vecs[_ri])
                    if _score > _query_best.get(_key, 0.0):
                        _query_best[_key] = _score
                    _candidate_smi.setdefault(_key, _mb_smiles[_ri])
                for _key, _score in _query_best.items():
                    _candidate_sum[_key] = _candidate_sum.get(_key, 0.0) + _score
            _nq = max(1, len(_sub))
            _ranked = sorted(((s / _nq, k) for k, s in _candidate_sum.items() if s > 0), reverse=True)
            if _ranked:
                _mb_n_valid += 1
                _top_score, _top_key = _ranked[0]
                _second_score = _ranked[1][0] if len(_ranked) > 1 else 0.0
                _mb_best_scores.append((str(_mid), _top_key, _top_score, _top_score - _second_score))
                # Gated High-Confidence Promotion Rule
                if _top_score >= 0.50 and (_top_score - _second_score) >= 0.10:
                    _row_ix = _mb_sub.index[_mb_sub.molecule_id.astype(str) == str(_mid)]
                    if len(_row_ix):
                        _old = [s for s in str(_mb_sub.at[_row_ix[0], 'smiles']).split(';') if s and s != 'CCO']
                        _ordered = [_candidate_smi[_top_key]] + _old
                        _unique = []
                        _seen = set()
                        for _smi in _ordered:
                            _k = chem.score_key(_smi) or _smi
                            if _k not in _seen:
                                _seen.add(_k)
                                _unique.append(_smi)
                        _mb_sub.at[_row_ix[0], 'smiles'] = ';'.join(_unique[:25])
                        _mb_n_promoted += 1

    _mb_sub.to_csv('submission.csv', index=False)
    print(f'[Apex v220 MassBank] Gated Retrieval Completed: {_mb_n_promoted} molecules promoted to Rank 1!', flush=True)
    print('MASSBANK_GATED_RETRIEVAL_SUMMARY', {
        'spectra': len(_mb),
        'structures': int(_mb['_key'].nunique()),
        'molecules_scored': _mb_n_valid,
        'mass_candidates': _mb_n_mass_candidates,
        'mode_refs': _mb_n_mode_refs,
        'top1_promoted': _mb_n_promoted,
        'min_cosine': 0.50,
        'min_margin': 0.10,
        'mass_ppm': 10.0,
        'score_examples': _mb_best_scores[:5]
    }, flush=True)
else:
    print('[Apex v220 MassBank] WARNING: MassBank dataset path not found, preserving base submission.csv', flush=True)
