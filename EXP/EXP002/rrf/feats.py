"""expA181 features: how a candidate's <=2-cut fragments explain a molecule's MS/MS spectra (D-2026-10-28-02).

Uses frag_v7c's enumerator (fragment_levels) unchanged; replaces its single score by a feature vector so a trained
ranker can weigh the pieces. Per spectrum (top 50 peaks): explained-intensity share by cut level (0 / <=1 / <=2),
linear and sqrt intensity, tol 0.005 and 0.01, dh = 0 only vs -2..+3, top-5 / top-10 peak coverage, matched-peak
fraction, largest unexplained peak, the frag_v7c default score. Aggregated mean / max over spectra. Per structure:
fragment-mass density and RDKit shape descriptors.

    spec_dicts(rows) -> list of spectrum dicts (as eval_mfl.spec_dicts, capped at MAX_SPEC)
    molecule_feats(spectra, smiles_list, cache) -> np.ndarray (n_cand, len(FEAT_NAMES)), NaN rows for unparsable
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('frag_v7c', ROOT / 'EXP/EXP002/mfl/frag_v7c.py')
FR = importlib.util.module_from_spec(_s); _s.loader.exec_module(FR)

MAX_SPEC = 8
MAX_PEAKS = 50
SPEC_NAMES = ['e0', 'e1', 'e2', 'sq_e1', 'sq_e2', 'e2_t10', 'sq_e2_t10', 'e2_dh0', 'top5', 'top10', 'nfrac',
              'max_unexpl', 'mfl']
STRUCT_NAMES = ['log_nfrag', 'n_heavy', 'n_bonds', 'rings', 'arom_rings', 'rot_bonds', 'fsp3', 'tpsa', 'logp',
                'ring_het', 'hbd', 'hba']
FEAT_NAMES = [f'{a}_{n}' for n in SPEC_NAMES for a in ('mean', 'max')] + STRUCT_NAMES


def spec_dicts(g):
    out = []
    for r in g.itertuples(index=False):
        mz = np.asarray(r.ms2_mzs, np.float64); it = np.asarray(r.ms2_normalized_intensities, np.float64)
        if not len(mz) or not np.isfinite(it).any() or np.nanmax(it) <= 0:
            continue
        out.append(dict(mz=mz, it=it / np.nanmax(it), adduct=r.adduct, prec=float(r.precursor_mz),
                        mode=1 if str(r.ionization_mode).lower().startswith('pos') else -1))
        if len(out) == MAX_SPEC:
            break
    return out


def _prep(s):
    mz = np.asarray(s['mz'], np.float64); it = np.asarray(s['it'], np.float64)
    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0)
    mz, it = mz[ok], it[ok]
    if not len(mz):
        return None
    top = np.argsort(-it, kind='stable')[:MAX_PEAKS]
    mz, it = mz[top], it[top]                     # sorted by intensity, descending
    cars = FR._carriers(s.get('adduct'), s.get('mode'))
    full = np.array([c + dh * FR.H for c in cars for dh in range(-2, 4)])
    dh0 = np.array(cars, np.float64)
    return dict(mz=mz, lin=it / it.sum(), sq=np.sqrt(it) / np.sqrt(it).sum(), it=it,
                q_full=(mz[None, :] - full[:, None]), q_dh0=(mz[None, :] - dh0[:, None]))


def _hits(arr, q, tol):
    if len(arr) == 0:
        return np.zeros(q.shape[1], bool)
    a = np.searchsorted(arr, q.ravel() - tol, 'left'); b = np.searchsorted(arr, q.ravel() + tol, 'right')
    return (b > a).reshape(q.shape).any(axis=0)


def _spec_feats(lv, p):
    h = {}
    for tol in (0.005, 0.01):
        c = np.zeros(p['q_full'].shape[1], bool); lev = []
        for arr in lv[:3]:
            c = c | _hits(arr, p['q_full'], tol); lev.append(c.copy())
        h[tol] = lev
    h0, h1, h2 = h[0.005]
    dh0 = np.zeros_like(h2)
    for arr in lv[:3]:
        dh0 |= _hits(arr, p['q_dh0'], 0.005)
    lin, sq, n = p['lin'], p['sq'], len(h2)
    unex = p['it'][~h2]
    best = np.where(h1, 1.0, np.where(h2, 0.6, 0.0))
    return [lin @ h0, lin @ h1, lin @ h2, sq @ h1, sq @ h2, lin @ h[0.01][2], sq @ h[0.01][2], lin @ dh0,
            h2[:5].mean(), h2[:10].mean(), h2.mean(), unex.max() if len(unex) else 0.0, lin @ best]


def _struct_feats(smi, lv):
    from rdkit import Chem
    from rdkit.Chem import Crippen, Descriptors, Lipinski, rdMolDescriptors
    m = Chem.MolFromSmiles(smi)
    ri = m.GetRingInfo()
    ring_het = sum(1 for a in m.GetAtoms() if a.IsInRing() and a.GetSymbol() not in ('C', 'H'))
    nfrag = sum(len(x) for x in lv[:3])
    return [np.log1p(nfrag), m.GetNumHeavyAtoms(), m.GetNumBonds(), ri.NumRings(),
            rdMolDescriptors.CalcNumAromaticRings(m), Lipinski.NumRotatableBonds(m), rdMolDescriptors.CalcFractionCSP3(m),
            rdMolDescriptors.CalcTPSA(m), Crippen.MolLogP(m), ring_het, Lipinski.NumHDonors(m), Lipinski.NumHAcceptors(m)]


def molecule_feats(spectra, smiles_list, cache=None):
    cache = {} if cache is None else cache
    preps = [p for p in (_prep(s) for s in spectra) if p is not None]
    out = np.full((len(smiles_list), len(FEAT_NAMES)), np.nan)
    for i, smi in enumerate(smiles_list):
        key = ('rrf', smi)
        if key not in cache:
            try:
                lv = FR.fragment_levels(smi, 2, 100, 40)
                cache[key] = None if lv is None else (lv, _struct_feats(smi, lv))
            except Exception:
                cache[key] = None
        c = cache[key]
        if c is None:
            continue
        lv, sf = c
        if preps:
            sp = np.array([_spec_feats(lv, p) for p in preps], float)
            out[i, :2 * len(SPEC_NAMES)] = np.stack([sp.mean(0), sp.max(0)], 1).ravel()
        out[i, 2 * len(SPEC_NAMES):] = sf
    return out


def zq(X):
    """Within-query z of the spectral columns (structure columns left raw)."""
    S = X[:, :2 * len(SPEC_NAMES)]
    mu = np.nanmean(S, 0) if len(S) else S
    sd = np.nanstd(S, 0) if len(S) else S
    with np.errstate(invalid='ignore', divide='ignore'):
        Z = np.where(sd > 0, (S - mu) / sd, 0.0)
    return np.hstack([X, Z])


def zq_groups(X, forms):
    """zq inside each same-formula group (training queries are single-formula, so panels are z'd the same way)."""
    out = np.full((len(X), X.shape[1] + 2 * len(SPEC_NAMES)), np.nan)
    groups = {}
    for i, f in enumerate(forms):
        groups.setdefault(f, []).append(i)
    for idx in groups.values():
        idx = np.asarray(idx)
        out[idx] = zq(X[idx])
    return out


ALL_NAMES =FEAT_NAMES + [f'z_{n}' for n in FEAT_NAMES[:2 * len(SPEC_NAMES)]]
