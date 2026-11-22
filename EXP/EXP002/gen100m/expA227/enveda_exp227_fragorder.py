"""expA227 (pre-registered in reports/expA227_prereg_2026-11-22.md): does adding child-106's untrained MetFrag-lite score
(frag_rescore.py, DEFAULT_CFG) to the merged candidates' order raise the spectrum-scored top-1 of an unseen NP-like structure?
Everything up to the merged order is expA226's code unchanged (same panel, class-3 removal, RNN + c3t + A128 candidates merged
by the HetAtomTautomer hash, base order z(f.z, fpnet_fold0) + 0.25 ln(1 + count)). New: the top HEAD candidates of the base
order are re-ordered among themselves by base + w * z(MetFrag-lite over the head) (DeeperNet's c3t design, w = 0.5 primary;
0.25 / 1.0 / MetFrag-only secondary); candidates below the head keep their ranks. CPU only.
Outputs (/kaggle/working): expA227.json (metrics + the rule's reading), expA227_ranks.csv (one row per structure).
"""
import glob
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import time

t0 = time.time()
W = '/kaggle/working'


def log(*a):
    print(f'[{time.time() - t0:7.0f}s]', *a, flush=True)


r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.03.3'])
if r.returncode != 0:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit'], check=True)
import numpy as np
import pandas as pd
import pyarrow.dataset as pds
import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem import Descriptors, rdMolDescriptors, rdMolHash
from rdkit.Chem.MolStandardize import rdMolStandardize
from multiprocessing import Pool

RDLogger.DisableLog('rdApp.*')
NCPU = os.cpu_count() or 4
K, BETA, PPM, NPER, MAX_SPEC, NDB = 500, 0.25, 10.0, 500, 16, 25
HEAD, WS, W_PRIMARY = 50, (0.25, 0.5, 1.0), 0.5
WORK_BUDGET_S = 7.5 * 3600
FAILFAST_N, FAILFAST_SHARE = 40, 0.2
ADD10 = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+NH4]+', '[M+K]+', '[M+CH2O2-H]-', '[M+Cl]-', '[M-H2O+H]+', '[M-2H2O+H]+',
         '[M-H2O-H]-'}
REPORT = {'rdkit': rdkit.__version__, 'K': K, 'beta': BETA, 'ppm': PPM, 'n_db': NDB, 'cpus': NCPU, 'stages': {},
          'head': HEAD, 'weights': list(WS), 'w_primary': W_PRIMARY}
FRAG_SRC = '"""Untrained MetFrag-lite re-scorer: how much MS/MS intensity a candidate\'s <=2-bond-cleavage fragments explain.\n\nIndependent of pv.py (same idea as pv.fragment_masses / explain_score_adduct, new code): enumerate the neutral masses\nof the connected pieces left after removing 1 or 2 bonds of the heavy-atom graph (implicit H stay on their atom),\nremember the fewest cleavages that give each mass, then match every peak against\n`neutral fragment + dh*H + charge carrier` for dh in `h_shifts` and the carriers the precursor adduct allows.\nA peak\'s credit is the weight of its cheapest explanation (1 for 0/1 cleavages, `w2` for 2, `w3` for 3),\nand a spectrum\'s score is the credited share of its (weighted) intensity. Defaults follow the forum ablation on a\n241-structure same-formula isomer panel (+0.065 MRR over the common baseline): w2=0.6, linear intensity,\ntol 0.005 Da, H shifts -2..+3, at most 2 cleavages. `BASELINE_CFG` is the common/pv.py-style setting.\n\n    score_molecule(spectra, cand_smiles, cfg=None, cache=None) -> list[float | None]\n\n`spectra`: list of dicts {mz: ndarray, it: ndarray (base peak = 1), adduct: str, prec: float, mode: +1/-1}.\nReturns one score per candidate (mean over the spectra that have peaks; higher = better), None if the SMILES does\nnot parse. Fragment masses are cached per SMILES in `cache` (a dict; pass one in to reuse it across molecules).\nThe enumeration is numba-compiled when numba is importable (pure-Python fallback otherwise, ~100x slower).\n"""\nfrom __future__ import annotations\n\nimport numpy as np\n\n# monoisotopic masses (same values as pv.AMU); other elements come from RDKit\'s periodic table\nAMU = {\'C\': 12.0, \'H\': 1.00782503207, \'N\': 14.0030740048, \'O\': 15.9949146196, \'P\': 30.97376163,\n       \'S\': 31.97207100, \'F\': 18.99840322, \'Cl\': 34.96885268, \'Br\': 78.9183371, \'I\': 126.904473,\n       \'Na\': 22.9897692809, \'K\': 38.96370668, \'Si\': 27.9769265325, \'B\': 11.0093054, \'Se\': 79.9165213}\nH = AMU[\'H\']\nE = 0.00054857990\nPROTON = H - E\nH2O = 2 * H + AMU[\'O\']\nNH4 = AMU[\'N\'] + 4 * H\nFORMATE = AMU[\'C\'] + 2 * H + 2 * AMU[\'O\']\n\n# charge carriers a fragment ion may keep, per precursor adduct (added to the neutral fragment mass)\nCARRIERS = {\n    \'[M+H]+\': (PROTON,), \'[M-H2O+H]+\': (PROTON,), \'[M-2H2O+H]+\': (PROTON,),\n    \'[M+NH4]+\': (PROTON, NH4 - E), \'[M+Na]+\': (PROTON, AMU[\'Na\'] - E), \'[M+K]+\': (PROTON, AMU[\'K\'] - E),\n    \'[M-H]-\': (-PROTON,), \'[M-H2O-H]-\': (-PROTON,), \'[M+CH2O2-H]-\': (-PROTON, FORMATE - PROTON),\n    \'[M+Cl]-\': (-PROTON, AMU[\'Cl\'] + E),\n}\n\nDEFAULT_CFG = dict(\n    w1=1.0,                      # credit for a peak explained by the precursor or a 1-bond cleavage\n    w2=0.6,                      # credit for a peak only explained by a 2-bond cleavage\n    w3=0.3,                      # credit for 3-bond cleavages (only used when max_breaks=3)\n    intensity=\'linear\',          # \'linear\' | \'sqrt\' | a float power applied to `it`\n    mz_power=0.0,                # extra peak weight (mz / prec) ** mz_power (0 = off)\n    tol=0.005,                   # absolute m/z tolerance, Da\n    h_shifts=tuple(range(-2, 4)),  # hydrogen shifts dh applied to neutral fragments (-2..+3)\n    max_breaks=2,                # bond cleavages per fragment (1..3)\n    max_bonds_2=100,             # above this many bonds only 1-bond cleavages are enumerated (cost cap)\n    max_bonds_3=40,              # above this many bonds 3-bond cleavages are skipped\n)\n# the common baseline (pv.py-style): all cleavages equal, sqrt intensity, 0.01 Da, H shifts -2..+2\nBASELINE_CFG = dict(DEFAULT_CFG, w2=1.0, intensity=\'sqrt\', tol=0.01, h_shifts=tuple(range(-2, 3)))\n\n\ndef resolve_cfg(cfg=None):\n    """DEFAULT_CFG updated with `cfg` (unknown keys raise, so typos in variants do not pass silently)."""\n    out = dict(DEFAULT_CFG)\n    for k, v in (cfg or {}).items():\n        if k not in out:\n            raise KeyError(f\'frag_rescore: unknown cfg key {k!r}\')\n        out[k] = v\n    out[\'h_shifts\'] = tuple(int(d) for d in out[\'h_shifts\'])\n    if not 1 <= int(out[\'max_breaks\']) <= 3:\n        raise ValueError(\'frag_rescore: max_breaks must be 1, 2 or 3\')\n    return out\n\n\n# ---------------------------------------------------------------------------------------------------------------\n# fragment enumeration (numba kernel with a pure-Python fallback: same source)\n# ---------------------------------------------------------------------------------------------------------------\ndef _find(parent, a):\n    while parent[a] != a:\n        parent[a] = parent[parent[a]]\n        a = parent[a]\n    return a\n\n\ndef _emit_components(n, w, ea, eb, removed, parent, acc, out_m, out_k, cnt, k):\n    """Union the kept bonds; if the graph splits, append each piece\'s mass with cleavage count k."""\n    for a in range(n):\n        parent[a] = a\n        acc[a] = 0.0\n    ncomp = n\n    for e in range(ea.shape[0]):\n        if removed[e]:\n            continue\n        ra = _find(parent, ea[e])\n        rb = _find(parent, eb[e])\n        if ra != rb:\n            parent[ra] = rb\n            ncomp -= 1\n    if ncomp < 2:\n        return cnt\n    for a in range(n):\n        r = _find(parent, a)\n        acc[r] += w[a]\n    for a in range(n):\n        if parent[a] == a:\n            out_m[cnt] = acc[a]\n            out_k[cnt] = k\n            cnt += 1\n    return cnt\n\n\ndef _enumerate(n, w, ea, eb, max_breaks, base_components):\n    """All piece masses after removing 1..max_breaks bonds (k = number removed); row 0.. are the intact pieces."""\n    nb = ea.shape[0]\n    n2 = nb * (nb - 1) // 2 if max_breaks >= 2 else 0\n    n3 = nb * (nb - 1) * (nb - 2) // 6 if max_breaks >= 3 else 0\n    cap = base_components + (base_components + 1) * nb + (base_components + 2) * n2 + (base_components + 3) * n3\n    out_m = np.empty(cap, np.float64)\n    out_k = np.empty(cap, np.int8)\n    parent = np.empty(n, np.int64)\n    acc = np.empty(n, np.float64)\n    removed = np.zeros(nb, np.bool_)\n    cnt = 0\n    for i in range(nb):\n        removed[i] = True\n        cnt = _emit_components(n, w, ea, eb, removed, parent, acc, out_m, out_k, cnt, 1)\n        if max_breaks >= 2:\n            for j in range(i + 1, nb):\n                removed[j] = True\n                cnt = _emit_components(n, w, ea, eb, removed, parent, acc, out_m, out_k, cnt, 2)\n                if max_breaks >= 3:\n                    for l in range(j + 1, nb):\n                        removed[l] = True\n                        cnt = _emit_components(n, w, ea, eb, removed, parent, acc, out_m, out_k, cnt, 3)\n                        removed[l] = False\n                removed[j] = False\n        removed[i] = False\n    return out_m[:cnt], out_k[:cnt]\n\n\ntry:  # numba is on the Kaggle image and in requirements.txt; NUMBA_CACHE_DIR is set by nb/01_setup.py\n    from numba import njit\n    _find = njit(cache=True, nogil=True)(_find)\n    _emit_components = njit(cache=True, nogil=True)(_emit_components)\n    _enumerate = njit(cache=True, nogil=True)(_enumerate)\n    HAVE_NUMBA = True\nexcept Exception:  # pragma: no cover - fallback path\n    HAVE_NUMBA = False\n\n\ndef mol_graph(smi):\n    """(atom masses incl. implicit H, bond begin idx, bond end idx, n connected pieces) or None if unparsable."""\n    from rdkit import Chem, RDLogger\n    RDLogger.DisableLog(\'rdApp.*\')\n    try:\n        m = Chem.MolFromSmiles(smi) if isinstance(smi, str) and smi else None\n    except Exception:\n        m = None\n    if m is None or m.GetNumAtoms() == 0:\n        return None\n    pt = Chem.GetPeriodicTable()\n    w = np.empty(m.GetNumAtoms(), np.float64)\n    for a in m.GetAtoms():\n        s = a.GetSymbol()\n        am = AMU.get(s)\n        if am is None:\n            am = pt.GetMostCommonIsotopeMass(s)\n        w[a.GetIdx()] = am + a.GetTotalNumHs() * H\n    ea = np.array([b.GetBeginAtomIdx() for b in m.GetBonds()], np.int64)\n    eb = np.array([b.GetEndAtomIdx() for b in m.GetBonds()], np.int64)\n    return w, ea, eb, len(Chem.GetMolFrags(m))\n\n\ndef fragment_levels(smi, max_breaks=2, max_bonds_2=100, max_bonds_3=40):\n    """Sorted neutral fragment masses grouped by the fewest cleavages that produce them: [k=0, k=1, ..., k=max].\n\n    k=0 holds the intact molecule (sum of its pieces, and each piece if the SMILES has several). None if the\n    SMILES does not parse.\n    """\n    g = mol_graph(smi)\n    if g is None:\n        return None\n    w, ea, eb, npieces = g\n    nb = len(ea)\n    mb = int(max_breaks)\n    if mb >= 3 and nb > max_bonds_3:\n        mb = 2\n    if mb >= 2 and nb > max_bonds_2:\n        mb = 1\n    levels = [np.array([w.sum()])]\n    if npieces > 1:  # salts / mixtures: each intact piece also counts as uncleaved\n        from rdkit import Chem\n        m = Chem.MolFromSmiles(smi)\n        levels = [np.unique(np.concatenate([[w.sum()], [w[list(ix)].sum() for ix in Chem.GetMolFrags(m)]]))]\n    if nb == 0:\n        return levels + [np.zeros(0) for _ in range(int(max_breaks))]\n    fm, fk = _enumerate(len(w), w, ea, eb, mb, npieces)\n    fm = np.concatenate([levels[0], fm])\n    fk = np.concatenate([np.zeros(len(levels[0]), np.int8), fk])\n    key = np.round(fm, 5)\n    order = np.lexsort((fk, key))                  # by mass, then fewest cleavages first\n    key, fm, fk = key[order], fm[order], fk[order]\n    first = np.ones(len(key), bool)\n    first[1:] = key[1:] != key[:-1]\n    fm, fk = fm[first], fk[first]\n    return [np.sort(fm[fk == k]) for k in range(int(max_breaks) + 1)]\n\n\n# ---------------------------------------------------------------------------------------------------------------\n# scoring\n# ---------------------------------------------------------------------------------------------------------------\ndef _carriers(adduct, mode):\n    c = CARRIERS.get(adduct)\n    if c is not None:\n        return c\n    if isinstance(adduct, str) and adduct.endswith(\'-\'):\n        return (-PROTON,)\n    if isinstance(adduct, str) and adduct.endswith(\'+\'):\n        return (PROTON,)\n    return (PROTON,) if (mode or 1) > 0 else (-PROTON,)\n\n\ndef _prep_spectrum(s, c):\n    """Peak weights and the neutral masses each peak would correspond to, for every (carrier, dh) pair."""\n    mz = np.asarray(s.get(\'mz\', ()), np.float64).ravel()\n    it = np.asarray(s.get(\'it\', ()), np.float64).ravel()\n    n = min(len(mz), len(it))\n    mz, it = mz[:n], it[:n]\n    ok = np.isfinite(mz) & np.isfinite(it) & (it > 0)\n    mz, it = mz[ok], it[ok]\n    if len(mz) == 0:\n        return None\n    p = c[\'intensity\']\n    iw = it if p == \'linear\' else np.sqrt(it) if p == \'sqrt\' else it ** float(p)\n    if c[\'mz_power\']:\n        prec = float(s.get(\'prec\') or mz.max())\n        iw = iw * (mz / prec) ** float(c[\'mz_power\'])\n    tot = iw.sum()\n    if not tot > 0:\n        return None\n    shifts = np.array([car + dh * H for car in _carriers(s.get(\'adduct\'), s.get(\'mode\')) for dh in c[\'h_shifts\']])\n    q = (mz[None, :] - shifts[:, None]).ravel()  # neutral mass needed, per (shift, peak)\n    return iw / tot, q, len(shifts), len(mz)\n\n\ndef _score_spectrum(levels, weights, prep, tol):\n    iw, q, ns, npk = prep\n    best = np.zeros(npk)\n    for arr, wt in zip(levels, weights):\n        if len(arr) == 0 or wt <= 0:\n            continue\n        a = np.searchsorted(arr, q - tol, \'left\')\n        b = np.searchsorted(arr, q + tol, \'right\')\n        hit = (b > a).reshape(ns, npk).any(axis=0)\n        best = np.where(hit & (wt > best), wt, best)\n    return float(iw @ best)\n\n\ndef candidate_levels(smi, cfg=None, cache=None):\n    """Cached fragment_levels for one SMILES under `cfg` (only the enumeration keys matter)."""\n    return _levels_cached(smi, resolve_cfg(cfg), cache)\n\n\ndef _levels_cached(smi, c, cache):\n    key = (smi, int(c[\'max_breaks\']), int(c[\'max_bonds_2\']), int(c[\'max_bonds_3\']))\n    if cache is not None and key in cache:\n        return cache[key]\n    try:\n        lv = fragment_levels(smi, c[\'max_breaks\'], c[\'max_bonds_2\'], c[\'max_bonds_3\'])\n    except Exception:\n        lv = None\n    if cache is not None:\n        cache[key] = lv\n    return lv\n\n\ndef score_molecule(spectra, cand_smiles, cfg=None, cache=None):\n    """One score per candidate: mean explained-intensity share over the molecule\'s spectra (None: unparsable)."""\n    c = resolve_cfg(cfg)\n    cache = {} if cache is None else cache\n    weights = [1.0, float(c[\'w1\']), float(c[\'w2\']), float(c[\'w3\'])][: int(c[\'max_breaks\']) + 1]\n    preps = [p for p in (_prep_spectrum(s, c) for s in (spectra or [])) if p is not None]\n    tol = float(c[\'tol\'])\n    out = []\n    for smi in cand_smiles:\n        lv = _levels_cached(smi, c, cache)\n        if lv is None:\n            out.append(None)\n            continue\n        if not preps:\n            out.append(0.0)\n            continue\n        out.append(float(np.mean([_score_spectrum(lv, weights, p, tol) for p in preps])))\n    return out\n\n\ndef warmup():\n    """Compile the numba kernel once (a few seconds) so the first real molecule is not charged for it."""\n    fragment_levels(\'CCOC(=O)c1ccccc1O\')\n    return HAVE_NUMBA\n'
FRAG_SHA = 'eeacdcf0afb173a8b438054d93c30f061df7c9c69d1ae32db3530b2916f2e6a7'
assert hashlib.sha256(FRAG_SRC.encode('utf-8')).hexdigest() == FRAG_SHA
with open(f'{W}/frag_rescore.py', 'w', encoding='utf-8') as _f:
    _f.write(FRAG_SRC)
sys.path.insert(0, W)
os.environ.setdefault('NUMBA_CACHE_DIR', '/tmp/numba_cache')
import frag_rescore as frag  # noqa: E402
REPORT['frag'] = dict(sha256=FRAG_SHA, cfg={k: (list(v) if isinstance(v, tuple) else v) for k, v in frag.DEFAULT_CFG.items()})


def save():
    with open(f'{W}/expA227.json', 'w') as f:
        json.dump(REPORT, f, indent=1, default=float)


def find(pat, must=None):
    hits = sorted(glob.glob(f'/kaggle/input/**/{pat}', recursive=True), key=len)
    if must:
        hits = [h for h in hits if must in h]
    if not hits:
        raise FileNotFoundError(pat)
    return hits[0]


CODE_DIR = os.path.dirname(os.path.dirname(find('casmi/engine.py', 'casmi26-v3-models')))
FOLD0 = find('fpnet_fold0.pt')
SPLIT = find('split.parquet', 'fold-safe')
POOL_DIR = os.path.dirname(find('pool_fp.npy', 'casmi26-v2-pool'))
GEN = find('gen_index.parquet')
TG = find('truths_gen.csv')
TRAIN = find('train.parquet')
C3G = os.path.dirname(find('c3gen.py'))
for fn in ('pool_meta.parquet', 'fp_bits.npy', 'c3t_cell.py', 'rules.py'):
    assert os.path.exists(os.path.join(C3G if fn.endswith('.py') else POOL_DIR, fn)), fn
REPORT['paths'] = dict(code=CODE_DIR, fold0=FOLD0, split=SPLIT, pool=POOL_DIR, gen=GEN, truths=TG, train=TRAIN, c3gen=C3G)
log('rdkit', rdkit.__version__, 'cpus', NCPU, json.dumps(REPORT['paths']))
sys.path.insert(0, CODE_DIR)
from casmi import chem, fpnet  # noqa: E402
from casmi.spectra import merge_spectra  # noqa: E402

_spec = importlib.util.spec_from_file_location('c3gen_main', os.path.join(C3G, 'c3gen.py'))
G = importlib.util.module_from_spec(_spec)
sys.modules['c3gen_main'] = G
_spec.loader.exec_module(G)
C = G.C
C.C3T_TAU, C.C3T_MU = float('inf'), float('inf')   # ungated, as DeeperNet's probe generator (Gen.run)
_TE = rdMolStandardize.TautomerEnumerator()


def ident(s, full=True):
    """expA223/expA225 identity of the stereo-free structure: (canonical SMILES, formula, HetAtomTautomer hash, plain
    InChIKey14); full=False returns the hash only."""
    m = Chem.MolFromSmiles(s) if isinstance(s, str) and s else None
    if m is None:
        return None
    try:
        Chem.RemoveStereochemistry(m)
        h = rdMolHash.MolHash(Chem.Mol(m), rdMolHash.HashFunction.HetAtomTautomer)
        if not full:
            return h
        return Chem.MolToSmiles(m), rdMolDescriptors.CalcMolFormula(m), h, Chem.MolToInchiKey(m)[:14]
    except Exception:
        return None


def metric_key(s):
    """the competition scorer's key (stereo removed, canonical tautomer, InChIKey14), as the pool's 'key' column"""
    m = Chem.MolFromSmiles(s) if isinstance(s, str) and s else None
    if m is None:
        return None
    try:
        Chem.RemoveStereochemistry(m)
        return Chem.MolToInchiKey(_TE.Canonicalize(m))[:14]
    except Exception:
        return None


def molecule_logits(bank, spectra):
    """UNIQ 1.1 runner's molecule_logits, unchanged (as expA225)."""
    items_s = []
    for s in spectra:
        pm, pi = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        items_s.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                            ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                            n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    items_m = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = merge_spectra([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        adducts = [s['adduct'] for s in grp]
        ad = max(adducts, key=adducts.count)
        items_m.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(ad),
                            ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                            n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    if not items_s:
        return None
    zs, _ = bank.logits_el(items_s)
    zm, _ = bank.logits_el(items_m)
    return (1.5 * 0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)


def select_spectra(frame, max_n=12):
    """child-106 cell 15 select_spectra, unchanged logic: MetFrag-lite input spectra of one structure."""
    out, by_bucket = [], {}
    for r in frame.itertuples(index=False):
        mz = np.asarray(r.ms2_mzs, dtype=float).ravel() if r.ms2_mzs is not None else np.zeros(0)
        it = np.asarray(r.ms2_normalized_intensities, dtype=float).ravel() if r.ms2_normalized_intensities is not None else np.zeros(0)
        n = min(len(mz), len(it))
        mz, it = mz[:n], it[:n]
        good = np.isfinite(mz) & np.isfinite(it) & (it > 0)
        if good.sum() < 5:
            continue
        order = np.argsort(it[good])[-120:]
        mz, it = mz[good][order], it[good][order]
        ce = r.collision_energy_ev
        try:
            e = float(np.mean(np.atleast_1d(np.asarray(ce, dtype=float)))) if ce is not None else 30.0
        except (TypeError, ValueError):
            e = 30.0
        e = e if np.isfinite(e) else 30.0
        adduct = str(r.adduct)
        mode = 1 if str(r.ionization_mode).lower() == 'positive' else -1
        try:
            prec = float(r.precursor_mz)
        except (TypeError, ValueError):
            prec = float(mz.max())
        item = {'mz': mz, 'it': it, 'adduct': adduct, 'prec': prec if np.isfinite(prec) else float(mz.max()), 'mode': mode}
        by_bucket.setdefault((adduct, round(e / 10)), []).append((int(good.sum()), item))
    for key in sorted(by_bucket):
        out += [v for _, v in sorted(by_bucket[key], key=lambda x: -x[0])[:2]]
    return out[:max_n]


# ------------------------------------------------------------------ 1. panel (two strata)
tg = pd.read_csv(TG)
sp = pd.read_parquet(SPLIT)
hold = set(sp.loc[sp['fold'] == 'hold', 'inchikey14'])
inr = tg['in_rnn_coconut'].astype(str).str.lower().eq('true')
pub = tg[~tg['libs'].str.contains('enveda-180') & ~tg['libs'].str.contains('enveda-np-examples') & ~inr]
popu = pub[pub['inchikey14'].isin(hold) & (pub['np_score'] > 0)].copy()
popu['contained'] = popu['gen_n'].notna()
c_share = float(popu['contained'].mean())
popu['h'] = popu['inchikey14'].map(lambda k: int(hashlib.md5(k.encode()).hexdigest(), 16))
pan = pd.concat([popu[popu['contained']].sort_values('h').head(NPER),
                 popu[~popu['contained']].sort_values('h').head(NPER)]).sort_values('h')
pan['split'] = np.where(pan['inchikey14'].map(lambda k: int(hashlib.md5(k.encode()).hexdigest()[-1], 16) % 2 == 0),
                        'dev', 'test')
REPORT['panel'] = dict(population=int(len(popu)), contained_share=c_share, used=int(len(pan)),
                       used_contained=int(pan['contained'].sum()))
log('panel', json.dumps(REPORT['panel']))
save()

# ------------------------------------------------------------------ 2. spectra, identity
keys = sorted(pan['inchikey14'])
tr = pds.dataset(TRAIN, format='parquet').to_table(
    columns=['inchikey14', 'normalized_smiles', 'ionization_mode', 'adduct', 'precursor_mz', 'ms2_mzs',
             'ms2_normalized_intensities', 'collision_energy_ev'],
    filter=pds.field('inchikey14').isin(keys)).to_pandas()
smi = tr.groupby('inchikey14')['normalized_smiles'].first()
info = {}
for k in keys:
    s = smi.get(k)
    idt = ident(s)
    m = Chem.MolFromSmiles(s) if isinstance(s, str) else None
    info[k] = dict(formula=idt[1] if idt else None, taut=idt[2] if idt else None, pkey=idt[3] if idt else None,
                   mkey=metric_key(s), mass=float(Descriptors.ExactMolWt(m)) if m is not None else np.nan)
for col in ('formula', 'taut', 'pkey', 'mkey', 'mass'):
    pan[col] = pan['inchikey14'].map(lambda k: info[k][col])
pan = pan[pan['formula'].notna() & pan['taut'].notna() & np.isfinite(pan['mass'].astype(float))].copy()
REPORT['stages']['spectra_s'] = time.time() - t0
save()

# ------------------------------------------------------------------ 3. RNN candidates (top K tautomer groups per formula)
forms = sorted(set(pan['formula']))
gt = pds.dataset(GEN, format='parquet').to_table(columns=['canon', 'formula', 'taut', 'n'],
                                                 filter=pds.field('formula').isin(forms)).to_pandas()
gt = gt[gt['taut'].notna()]
agg = (gt.sort_values(['formula', 'taut', 'n', 'canon'], ascending=[True, True, False, True])
         .groupby(['formula', 'taut'], sort=False).agg(canon=('canon', 'first'), n=('n', 'sum')).reset_index()
         .sort_values(['formula', 'n', 'canon'], ascending=[True, False, True], kind='stable'))
agg['pos'] = agg.groupby('formula').cumcount() + 1
cand = agg[agg['pos'] <= K]
RNN = {f: (d['taut'].tolist(), d['canon'].tolist(), d['n'].to_numpy(dtype=np.float64)) for f, d in cand.groupby('formula', sort=False)}
del gt, agg, cand
log('RNN candidates for', len(RNN), 'formulas')
REPORT['stages']['rnn_s'] = time.time() - t0
save()

# ------------------------------------------------------------------ 4. FPNet logits (fold-safe checkpoint only)
import torch  # noqa: E402
torch.set_num_threads(NCPU)
bank = fpnet.ModelBank([FOLD0], device='cpu')
POOL_BITS = np.load(os.path.join(POOL_DIR, 'fp_bits.npy'))
assert bank.nbits == len(POOL_BITS), (bank.nbits, len(POOL_BITS))
Z, nolog, SPEC = {}, 0, {}
PANSET = set(pan['inchikey14'])
for k, sub in tr.groupby('inchikey14', sort=True):
    if k not in PANSET:
        continue
    spectra = []
    for rr in sub.itertuples():
        if rr.adduct not in ADD10 or rr.ms2_mzs is None or len(rr.ms2_mzs) == 0:
            continue
        ce = rr.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        spectra.append(dict(mz=np.asarray(rr.ms2_mzs, np.float64), it=np.asarray(rr.ms2_normalized_intensities, np.float64),
                            mode=1 if str(rr.ionization_mode).lower().startswith('pos') else -1, adduct=rr.adduct,
                            prec=float(rr.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                            ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    try:
        z = molecule_logits(bank, spectra[:MAX_SPEC]) if spectra else None
    except Exception:
        z = None
    if z is None:
        nolog += 1
        continue
    Z[k] = np.asarray(z, np.float32)
    SPEC[k] = select_spectra(sub[sub['adduct'].isin(ADD10)])
pan = pan[pan['inchikey14'].isin(set(Z))].copy()
del bank, tr
REPORT['logits'] = dict(structures=len(Z), no_logits=nolog, frag_spectra_median=float(np.median([len(v) for v in SPEC.values()])) if SPEC else 0.0,
                        frag_no_spectra=int(sum(len(v) == 0 for v in SPEC.values())))
REPORT['stages']['logits_s'] = time.time() - t0
log('logits', len(Z), 'none', nolog)
save()

# ------------------------------------------------------------------ 5. pool + generators (shared with the forked workers)
POOL = C.C3TPool(POOL_DIR)
_pm = pd.read_parquet(os.path.join(POOL_DIR, 'pool_meta.parquet'), columns=['mass'])
MASS = _pm['mass'].to_numpy(dtype=np.float64)
ORD = np.argsort(MASS, kind='stable')
MASS_S = MASS[ORD]
del _pm
RULES = G.rules_all()
log('pool', len(POOL.key), 'rules', len(RULES))
frag.warmup()   # compile the numba kernel before the fork, so the workers inherit it
FCACHE = {}


class Excl:
    """the pool's keys minus the simulated class-3 structure's keys"""
    def __init__(self, base, drop):
        self.base, self.drop = base, drop

    def __contains__(self, k):
        return k not in self.drop and k in self.base


def rank_of(vals, t):
    """1 + number strictly better + half the ties (expA225); non-finite scores rank last"""
    v = np.where(np.isfinite(vals), vals, -np.inf)
    x = v[t]
    return 1.0 + float((v > x).sum()) + 0.5 * float((v == x).sum() - 1)


def zstd(a):
    a = np.asarray(a, dtype=np.float64)
    fin = np.isfinite(a)
    if fin.sum() < 2:
        return np.where(fin, 0.0, np.nan)
    b = np.where(fin, a, np.nan)
    return np.where(fin, (a - np.nanmean(b)) / (np.nanstd(b) + 1e-9), np.nan)


def work(args):
    ik, formula, taut, pkey, mkey, mass, split, contained = args
    t1 = time.time()
    z = Z[ik]
    sc = C.C3TScorer(POOL.bits)
    row = dict(inchikey14=ik, formula=formula, split=split, contained=bool(contained))
    ids_f = list(POOL.by_f.get(formula, []))
    drop = {i for i in ids_f if POOL.key[i] in (pkey, mkey) or ident(POOL.smiles[i], full=False) == taut}
    row['pool_rows_dropped'] = len(drop)
    if drop:
        POOL.by_f[formula] = [i for i in ids_f if i not in drop]
    try:
        excl = Excl(POOL.keys, {POOL.key[i] for i in drop} | {pkey, mkey})
        # database list: top NDB pool structures within +-PPM of the target by f.z (the structure's rows removed)
        lo, hi = np.searchsorted(MASS_S, [mass * (1 - PPM * 1e-6), mass * (1 + PPM * 1e-6)])
        ids = [int(i) for i in ORD[lo:hi] if int(i) not in drop]
        db = []
        if ids:
            fz = POOL.fz(ids, z)
            db = [POOL.smiles[ids[j]] for j in np.argsort(-fz)[:NDB]]
        row['window_n'], row['db_n'] = len(ids), len(db)
        if db:
            c3 = C.c3t_molecule(z, db, -1.0, mass, POOL, sc, None, None, None, drop_key=mkey, exclude=excl)
            fa = G.db_forms(db, z, sc, G.A128['nform'])
            ka, _, sa = G.generate_a(fa, RULES, POOL, z, sc, mass, G.A128['sel'], G.A128['npar'], G.A128['b'], excl)
        else:
            c3, fa, ka, sa = {}, [], [], {}
        c3_smi = list(c3.get('top', []))
        a_smi = [sa[k_] for k_ in ka]
        row.update(c3t_fired=bool(c3.get('fire', False)), c3t_gen=int(c3.get('n_gen', 0)), c3t_kept=len(c3_smi),
                   a128_kept=len(a_smi), true_formula_in_db_forms=formula in fa, true_formula_in_db_top3=formula in fa[:3])
        # candidates keyed by the HetAtomTautomer hash; RNN groups keep their sampling count, transform products count 0
        rt, rc, rn = RNN.get(formula, ([], [], np.zeros(0)))
        cands = {}
        for h_, s_, n_ in zip(rt, rc, rn):
            if h_ not in cands:
                cands[h_] = [s_, float(n_), 'rnn']
        n_rnn = len(cands)
        trans = {}
        c3h, ah = set(), set()
        for src, lst, hs in (('c3t', c3_smi, c3h), ('a128', a_smi, ah)):
            for s_ in lst:
                h_ = ident(s_, full=False)
                if not h_:
                    continue
                hs.add(h_)
                trans.setdefault(h_, s_)
                if h_ not in cands:
                    cands[h_] = [s_, 0.0, src]
        hk = list(cands)
        scores = sc.fz([cands[h_][0] for h_ in hk], z)
        cnt = np.array([cands[h_][1] for h_ in hk], dtype=np.float64)
        row.update(n_rnn=n_rnn, n_trans=len(trans), n_merged=len(hk), t_in_rnn=taut in hk[:n_rnn],
                   t_in_c3t=taut in c3h, t_in_a128=taut in ah, t_src=cands[taut][2] if taut in cands else None)
        if taut in cands:
            ti = hk.index(taut)
            row['truth_fz_finite'] = bool(np.isfinite(scores[ti]))
            base_c = zstd(scores) + BETA * np.log1p(cnt)
            row['rank_merged'] = rank_of(base_c, ti)
            bc = np.where(np.isfinite(base_c), base_c, -np.inf)
            head = [int(i) for i in np.argsort(-bc, kind='stable')[:HEAD] if np.isfinite(bc[i])]
            row['truth_in_head'] = ti in head
            if len(FCACHE) > 30000:
                FCACHE.clear()
            tf = time.time()
            fv = np.array([np.nan if v is None else float(v) for v in
                           frag.score_molecule(SPEC.get(ik) or [], [cands[hk[i]][0] for i in head], cache=FCACHE)], dtype=float) if head else np.zeros(0)
            row['frag_secs'] = round(time.time() - tf, 2)
            row['frag_finite_share'] = float(np.isfinite(fv).mean()) if len(fv) else 0.0
            fz_ = np.nan_to_num(zstd(fv)) if len(fv) else fv
            if ti in head:
                j = head.index(ti)
                row['truth_frag'] = float(fv[j]) if np.isfinite(fv[j]) else None
                hb = bc[head]
                for w_ in WS:
                    row[f'rank_f{w_:g}'.replace('.', '')] = rank_of(hb + w_ * fz_, j)
                row['rank_fonly'] = rank_of(np.where(np.isfinite(fv), fv, -np.inf), j)
            else:
                for w_ in WS:
                    row[f'rank_f{w_:g}'.replace('.', '')] = row['rank_merged']
                row['rank_fonly'] = row['rank_merged']
            if ti < n_rnn:
                row['rank_rnn'] = rank_of(zstd(scores[:n_rnn]) + BETA * np.log1p(cnt[:n_rnn]), ti)
        if taut in trans:
            th = list(trans)
            row['rank_transforms_only'] = rank_of(sc.fz([trans[h_] for h_ in th], z), th.index(taut))
    except Exception as e:
        row['error'] = repr(e)[:300]
    finally:
        if drop:
            POOL.by_f[formula] = ids_f
    row['secs'] = round(time.time() - t1, 2)
    return row


# ------------------------------------------------------------------ 6. run (task order = md5, so a budget cut keeps both strata)
tasks = [(r_.inchikey14, r_.formula, r_.taut, r_.pkey, r_.mkey, float(r_.mass), r_.split, bool(r_.contained))
         for r_ in pan.itertuples()]
rows, t_w = [], time.time()
with Pool(NCPU) as pool:
    for i, row in enumerate(pool.imap_unordered(work, tasks, chunksize=1)):
        rows.append(row)
        if i % 50 == 0:
            log('structures', i, 'of', len(tasks), 'last secs', row.get('secs'), row.get('error', ''))
            pd.DataFrame(rows).to_csv(f'{W}/expA227_ranks.csv', index=False)
        if len(rows) == FAILFAST_N and sum('error' in x for x in rows) > FAILFAST_SHARE * FAILFAST_N:
            log('FAIL-FAST: errors in', sum('error' in x for x in rows), 'of', FAILFAST_N)
            REPORT['failfast'] = [x.get('error') for x in rows if 'error' in x][:5]
            pool.terminate()
            break
        if time.time() - t_w > WORK_BUDGET_S:
            log('work budget reached at', i)
            REPORT['budget_cut_at'] = i
            pool.terminate()
            break
R = pd.DataFrame(rows)
R.to_csv(f'{W}/expA227_ranks.csv', index=False)
REPORT['stages']['work_s'] = time.time() - t0
REPORT['errors'] = int(R['error'].notna().sum()) if 'error' in R else 0
REPORT['secs_per_structure'] = dict(median=float(R['secs'].median()), p90=float(R['secs'].quantile(0.9)))
save()


# ------------------------------------------------------------------ 7. metrics and the pre-registered reading
def rr_of(col, d):
    rk = d[col].astype(float).fillna(np.inf).to_numpy() if col in d else np.full(len(d), np.inf)
    return rk, np.where(rk <= 25, 1.0 / rk, 0.0)


def strat(d, col):
    if not len(d):
        return dict(n=0)
    rk, rr = rr_of(col, d)
    return dict(n=int(len(d)), top1=float((rk <= 1).mean()), top5=float((rk <= 5).mean()), top25=float((rk <= 25).mean()),
                mrr25=float(rr.mean()))


def share(d, col):
    return float(d[col].astype(float).mean()) if len(d) and col in d else None


ok = R[R['error'].isna()] if 'error' in R else R
out = {}
for sp_name in ('dev', 'test', 'all'):
    d0 = ok if sp_name == 'all' else ok[ok['split'] == sp_name]
    out[sp_name] = {}
    for stn, ds in (('contained', d0[d0['contained']]), ('not_contained', d0[~d0['contained']])):
        out[sp_name][stn] = {m: strat(ds, m) for m in ('rank_merged', 'rank_f025', 'rank_f05', 'rank_f1', 'rank_fonly')}
        out[sp_name][stn]['containment'] = {c_: share(ds, c_) for c_ in ('t_in_rnn', 't_in_c3t', 't_in_a128',
                                                                        'true_formula_in_db_forms', 'true_formula_in_db_top3', 'truth_in_head')}
REPORT['metrics'] = out
try:
    te = ok[ok['split'] == 'test']
    A, B = te[te['contained']], te[~te['contained']]
    c = c_share
    ra_m, rra_m = rr_of('rank_f05', A)
    ra_r, rra_r = rr_of('rank_merged', A)
    rb_m, rrb_m = rr_of('rank_f05', B)
    rb_r, rrb_r = rr_of('rank_merged', B)
    mean = lambda x: float(x.mean()) if len(x) else 0.0
    t1_m = c * mean((ra_m <= 1).astype(float)) + (1 - c) * mean((rb_m <= 1).astype(float))
    t1_r = c * mean((ra_r <= 1).astype(float)) + (1 - c) * mean((rb_r <= 1).astype(float))
    m_m = c * mean(rra_m) + (1 - c) * mean(rrb_m)
    m_r = c * mean(rra_r) + (1 - c) * mean(rrb_r)
    da, db_ = rra_m - rra_r, rrb_m - rrb_r
    rng = np.random.default_rng(0)
    diffs = []
    for _ in range(2000):
        xa = da[rng.integers(0, len(da), len(da))].mean() if len(da) else 0.0
        xb = db_[rng.integers(0, len(db_), len(db_))].mean() if len(db_) else 0.0
        diffs.append(c * xa + (1 - c) * xb)
    lo, hi = np.percentile(diffs, [5, 95])
    passed = bool(t1_m >= t1_r + 0.02 and lo > 0)
    t3 = lambda col: c * mean((rr_of(col, A)[0] <= 3).astype(float)) + (1 - c) * mean((rr_of(col, B)[0] <= 3).astype(float))
    REPORT['reading'] = dict(c=c, n_test_contained=int(len(A)), n_test_not=int(len(B)), top1_frag05=t1_m, top1_base=t1_r,
                             top1_diff=t1_m - t1_r, top3_frag05=t3('rank_f05'), top3_base=t3('rank_merged'),
                             mrr_frag05=m_m, mrr_base=m_r, mrr_diff=m_m - m_r,
                             ci90=[float(lo), float(hi)], verdict='PASS' if passed else 'FAIL',
                             note='invalid if errors, fail-fast or a budget cut left a stratum under 100 test rows')
except Exception as e:
    REPORT['reading'] = dict(error=repr(e)[:300])
REPORT['stages']['total_s'] = time.time() - t0
save()
log('READING', json.dumps(REPORT['reading']))
log('done')
