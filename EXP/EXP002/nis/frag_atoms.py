"""expA184 FRAGX (D-2026-10-28-05): <=2-cut fragments WITH their atoms; sibling of EXP/EXP002/mfl/frag_v7c.py.

What: frag_v7c enumerates the neutral masses of the pieces left after cutting 1 or 2 bonds of the heavy-atom graph and
keeps, per unique mass (rounded to 1e-5 Da), the fewest cuts that give it. FRAGX needs to know which atoms each of
those fragments holds, so this module runs the same enumeration (same order, same float sums, same dedup) and also
returns, for the cheapest-cut representative of every unique mass, its cut bonds (b1, b2; -1 = none) and one root
atom (-1 = whole molecule). The atom set is recovered later by a flood fill from the root with the cut bonds removed
(model_fragx.token_members). `assert_parity` checks that the unique-mass sets per cut level equal
frag_v7c.fragment_levels exactly (plan sec. 4; run on 300 pool SMILES before S0).
Also here: the explicit charge-carrier table for FRAGX's delta bias (frag_v7c.CARRIERS + every adduct with >= 0.5 % of
enveda-180 spectra or in the visible test, incl. the 2M forms; frag_v7c's sign rule for anything else) and the
atom / bond featurizer of the candidate graph (no stereo, no Morgan bits, no popularity: plan sec. 3.1 / leak check 6).

    fragments(smi) -> dict | None      graph arrays + all unique fragments (sorted by mass) + <= MAX_TOK tokens
    carriers(adduct, mode) -> tuple    charge carriers (added to a neutral fragment mass) for the delta bias
    python EXP/EXP002/nis/frag_atoms.py --parity 300
"""
from __future__ import annotations

import argparse
import importlib.util
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
# registered in sys.modules: numba (0.68) can only reload frag_v7c's on-disk-cached kernels in a later process when their
# module is importable by name (else 'No module named <dynamic>'). Set NUMBA_CACHE_DIR to a fresh folder in kernels.
FR = sys.modules.get('frag_v7c')
if FR is None or not hasattr(FR, 'fragment_levels'):
    _s = importlib.util.spec_from_file_location('frag_v7c', ROOT / 'EXP/EXP002/mfl/frag_v7c.py')
    FR = importlib.util.module_from_spec(_s); sys.modules['frag_v7c'] = FR; _s.loader.exec_module(FR)

MAX_TOK = 256                    # fragment tokens per candidate (plan 3.1.3)
MAX_BONDS_2 = FR.DEFAULT_CFG['max_bonds_2']   # above this many bonds frag_v7c enumerates 1-cuts only; same here
H, E, PROTON = FR.H, FR.E, FR.PROTON
ACETATE = 2 * FR.AMU['C'] + 4 * H + 2 * FR.AMU['O']
BR = FR.AMU['Br']

# explicit carriers (plan 3.2 "Adducts"): frag_v7c's table plus the 2M forms (the dimer's fragments are monomer pieces
# that keep the same carriers as the matching [M+X] adduct), acetate and bromide. build_nis asserts coverage.
CARRIERS = dict(FR.CARRIERS)
CARRIERS.update({
    '[2M+H]+': (PROTON,), '[2M+Na]+': (PROTON, FR.AMU['Na'] - E), '[2M+NH4]+': (PROTON, FR.NH4 - E),
    '[2M+K]+': (PROTON, FR.AMU['K'] - E), '[2M-H]-': (-PROTON,), '[2M+CH2O2-H]-': (-PROTON, FR.FORMATE - PROTON),
    '[M+C2H4O2-H]-': (-PROTON, ACETATE - PROTON), '[2M+C2H4O2-H]-': (-PROTON, ACETATE - PROTON),
    '[M+Br]-': (-PROTON, BR + E),
})
ADDUCTS = sorted(CARRIERS)       # embedding vocabulary: id = index + 1, 0 = unknown adduct


def carriers(adduct, mode):
    """Explicit entry, else frag_v7c's fallback (sign of the adduct string, then the ionisation mode)."""
    c = CARRIERS.get(adduct)
    return c if c is not None else FR._carriers(adduct, mode)


def adduct_id(adduct):
    try:
        return ADDUCTS.index(adduct) + 1
    except ValueError:
        return 0


# ---------------------------------------------------------------------------------------------------------------
# enumeration: frag_v7c._emit_components / _enumerate line by line, plus (b1, b2, root) per emitted piece
# ---------------------------------------------------------------------------------------------------------------
def _emit_x(n, w, ea, eb, removed, parent, acc, out_m, out_k, out_b1, out_b2, out_r, cnt, k, b1, b2):
    for a in range(n):
        parent[a] = a
        acc[a] = 0.0
    ncomp = n
    for e in range(ea.shape[0]):
        if removed[e]:
            continue
        ra = _find(parent, ea[e])
        rb = _find(parent, eb[e])
        if ra != rb:
            parent[ra] = rb
            ncomp -= 1
    if ncomp < 2:
        return cnt
    for a in range(n):
        r = _find(parent, a)
        acc[r] += w[a]
    for a in range(n):
        if parent[a] == a:
            out_m[cnt] = acc[a]
            out_k[cnt] = k
            out_b1[cnt] = b1
            out_b2[cnt] = b2
            out_r[cnt] = a
            cnt += 1
    return cnt


def _enumerate_x(n, w, ea, eb, max_breaks, base_components):
    nb = ea.shape[0]
    n2 = nb * (nb - 1) // 2 if max_breaks >= 2 else 0
    cap = base_components + (base_components + 1) * nb + (base_components + 2) * n2
    out_m = np.empty(cap, np.float64)
    out_k = np.empty(cap, np.int8)
    out_b1 = np.empty(cap, np.int32)
    out_b2 = np.empty(cap, np.int32)
    out_r = np.empty(cap, np.int32)
    parent = np.empty(n, np.int64)
    acc = np.empty(n, np.float64)
    removed = np.zeros(nb, np.bool_)
    cnt = 0
    for i in range(nb):
        removed[i] = True
        cnt = _emit_x(n, w, ea, eb, removed, parent, acc, out_m, out_k, out_b1, out_b2, out_r, cnt, 1, i, -1)
        if max_breaks >= 2:
            for j in range(i + 1, nb):
                removed[j] = True
                cnt = _emit_x(n, w, ea, eb, removed, parent, acc, out_m, out_k, out_b1, out_b2, out_r, cnt, 2, i, j)
                removed[j] = False
        removed[i] = False
    return out_m[:cnt], out_k[:cnt], out_b1[:cnt], out_b2[:cnt], out_r[:cnt]


def _find(parent, a):            # = frag_v7c._find (local copy so this module's kernels need no cross-module dispatcher)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


if FR.HAVE_NUMBA:
    from numba import njit
    _find = njit(nogil=True)(_find)          # no on-disk cache here (compiles in ~1 s)
    _emit_x = njit(nogil=True)(_emit_x)
    _enumerate_x = njit(nogil=True)(_enumerate_x)

ELEMENTS = ['C', 'N', 'O', 'S', 'P', 'F', 'Cl', 'Br', 'I', 'Si', 'B', 'Se', 'Na', 'K']   # id = index + 1, 0 = other
ATOM_CARD = (len(ELEMENTS) + 1, 7, 5, 2, 2, 5)    # element, degree (<=6), total H (<=4), aromatic, in ring, charge -2..2
BOND_CARD = (5, 2, 2)                             # order (1/2/3/aromatic/other), in ring, conjugated


def _graph_feats(m):
    ax = np.zeros((m.GetNumAtoms(), 6), np.int8)
    for a in m.GetAtoms():
        s = a.GetSymbol()
        ax[a.GetIdx()] = (ELEMENTS.index(s) + 1 if s in ELEMENTS else 0, min(a.GetDegree(), 6), min(a.GetTotalNumHs(), 4),
                          int(a.GetIsAromatic()), int(a.IsInRing()), min(max(a.GetFormalCharge(), -2), 2) + 2)
    return ax


def fragments(smi, max_tok=MAX_TOK):
    """Graph + fragments of one SMILES, or None if it does not parse (frag_v7c.mol_graph semantics).

    keys: atom_x (n,6) int8, bond_ab (nb,2) int16, bond_x (nb,3) int8; f_mass / f_lvl: every unique fragment mass
    (sorted ascending; float64) and its fewest cuts (the frag_v7c levels); t_mass / t_lvl / t_cut (b1, b2, root): the
    first max_tok fragments in token order = cut level ascending, then larger mass first (plan 3.1.3 "k <= 1, then
    k = 2 by size"; size = mass, the simplest reading); n_frag = number of unique fragments before the cap.
    """
    from rdkit import Chem
    g = FR.mol_graph(smi)
    if g is None:
        return None
    w, ea, eb, npieces = g
    m = Chem.MolFromSmiles(smi)
    nb = len(ea)
    mb = 2 if nb <= MAX_BONDS_2 else 1
    if npieces > 1:   # frag_v7c: np.unique of the whole-molecule sum and each piece's sum, all at k = 0
        ms = np.array([w.sum()] + [w[list(ix)].sum() for ix in Chem.GetMolFrags(m)])
        rs = np.array([-1] + [ix[0] for ix in Chem.GetMolFrags(m)], np.int32)
        l0, first0 = np.unique(ms, return_index=True)
        r0 = rs[first0]
    else:
        l0, r0 = np.array([w.sum()]), np.array([-1], np.int32)
    if nb:
        em, ek, e1, e2, er = _enumerate_x(len(w), w, ea, eb, mb, npieces)
    else:
        em, ek, e1, e2, er = (np.zeros(0), np.zeros(0, np.int8)) + tuple(np.zeros(0, np.int32) for _ in range(3))
    fm = np.concatenate([l0, em]); fk = np.concatenate([np.zeros(len(l0), np.int8), ek])
    b1 = np.concatenate([np.full(len(l0), -1, np.int32), e1]); b2 = np.concatenate([np.full(len(l0), -1, np.int32), e2])
    rt = np.concatenate([r0, er])
    key = np.round(fm, 5)
    order = np.lexsort((fk, key))                  # = frag_v7c.fragment_levels: by mass, then fewest cuts first
    key, fm, fk, b1, b2, rt = key[order], fm[order], fk[order], b1[order], b2[order], rt[order]
    first = np.ones(len(key), bool)
    first[1:] = key[1:] != key[:-1]
    fm, fk, b1, b2, rt = fm[first], fk[first], b1[first], b2[first], rt[first]
    to = np.lexsort((-fm, fk))[:max_tok]
    return dict(atom_x=_graph_feats(m), bond_ab=np.stack([ea, eb], 1).astype(np.int16).reshape(-1, 2),
                bond_x=_bond_feats(m), f_mass=fm, f_lvl=fk.astype(np.int8), t_mass=fm[to], t_lvl=fk[to].astype(np.int8),
                t_cut=np.stack([b1[to], b2[to], rt[to]], 1).astype(np.int16).reshape(-1, 3), n_frag=len(fm))


def _bond_feats(m):
    bx = np.zeros((m.GetNumBonds(), 3), np.int8)
    for b in m.GetBonds():
        bx[b.GetIdx()] = ({1.0: 0, 2.0: 1, 3.0: 2, 1.5: 3}.get(b.GetBondTypeAsDouble(), 4), int(b.IsInRing()),
                          int(b.GetIsConjugated()))
    return bx


def levels_of(fr, max_breaks=2):
    """frag_v7c.fragment_levels layout rebuilt from fragments(): [sorted masses with k = 0, 1, 2]."""
    return [np.sort(fr['f_mass'][fr['f_lvl'] == k]) for k in range(max_breaks + 1)]


def assert_parity(smiles):
    """Unique-mass sets per level == frag_v7c.fragment_levels (exact float equality) for every SMILES."""
    n_ok = n_none = 0
    for s in smiles:
        a, b = fragments(s), FR.fragment_levels(s, 2, MAX_BONDS_2, FR.DEFAULT_CFG['max_bonds_3'])
        if a is None or b is None:
            assert a is None and b is None, f'parse disagreement: {s}'
            n_none += 1
            continue
        la = levels_of(a)
        assert len(la) == len(b) and all(np.array_equal(x, y) for x, y in zip(la, b)), f'mass-set mismatch: {s}'
        n_ok += 1
    return n_ok, n_none


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--parity', type=int, default=300)
    a = ap.parse_args()
    import pandas as pd
    p = pd.read_parquet(ROOT / 'data/external/v2pool/pool_meta.parquet', columns=['smiles'])
    smi = p.smiles.sample(n=a.parity, random_state=184).tolist()
    t0 = time.time(); n_ok, n_none = assert_parity(smi)
    fr = [fragments(s) for s in smi]
    nf = np.array([f['n_frag'] for f in fr if f]); nt = np.array([len(f['t_mass']) for f in fr if f])
    print(f'PARITY OK: {n_ok} SMILES equal to frag_v7c mass sets per level, {n_none} unparsable by both; numba '
          f'{FR.HAVE_NUMBA}; {time.time() - t0:.1f}s', flush=True)
    print(f'unique fragments per structure: mean {nf.mean():.0f}, median {np.median(nf):.0f}, max {nf.max()}; tokens '
          f'mean {nt.mean():.0f}; capped at {MAX_TOK}: {(nf > MAX_TOK).mean():.1%}', flush=True)


if __name__ == '__main__':
    main()
