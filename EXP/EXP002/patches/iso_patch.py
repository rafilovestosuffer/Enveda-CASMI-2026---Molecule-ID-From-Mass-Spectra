"""ISO generator cell (D-2026-10-20-12): isomer moves on engine 1's own top pool candidates (same-mass, best-matching
known structures) as class-3 parents, ranked by DreamsFP D2 f.z. Inserted right after the base-list cell (BASE holds
engine 1's ranked lists with '|gen' tags); fills ISO_BY_MID = {molecule_id: [SMILES, D2 order]} and changes nothing else.

For each molecule: the first ISO_K non-generated candidates of BASE (pool structures) are parents; products =
casmi.derive(parent, target - mass(parent)) (delta ~0: engine 1's own remove+add rule pairs, i.e. substituent moves)
U same-mass substituent swaps (smaller side of each single cut replaced by a swaplib substituent of the same capped
mass; <= 40 per cut, <= 300 per parent). Ranked by D2 f.z on raw fingerprints, then the top 200 are standardised and
keyed (chem.standardize_smiles / score_key), BASE keys and pool-window keys excluded, mass re-checked within the
generator tolerance, the first ISO_MAX kept. Logic as EXP/EXP002/harness/sim1x_iso_diag.py (expA134).
"""

ISO_CELL = r'''# ---- ISO generator (D-2026-10-20-12): isomer moves on engine 1's top pool candidates, ranked by D2 f.z
from casmi import derive as _idv
from casmi.spectra import merge_spectra as _img
from rdkit import Chem as _ICh
from rdkit.Chem import rdMMPA as _IMMPA
from rdkit.Chem.Descriptors import ExactMolWt as _IEMW
_isd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))
assert _isd2, 'dreamsfp_d2.pt not attached'
sys.path.insert(0, os.path.dirname(_isd2[0]))
import dreams_model as _isdm
_isdm.patch_fpnet_load_model()
_ISB = fpnet.ModelBank([_isd2[0]], device=dev)
_ISL = pd.read_parquet(find('swaplib.parquet'))
_IS_SUB = _ISL['sub'].values; _IS_M = _ISL['mass'].values.astype(np.float64)
assert np.all(np.diff(_IS_M) >= 0)
_IS_MH = 1.00782503207
ISO_K, ISO_MAX = 5, 100
ISO_BY_MID, ISO_FZ_BY_MID, ISO_STATS = {}, {}, dict(molecules=0, with_products=0, products=0, budget_stop=0)
ISO_BUDGET_S = globals().get('ISO_BUDGET_S')     # None: no time budget
_IS_CM = {}
def _is_heavy(smi):
    s = smi.replace('Cl', 'X').replace('Br', 'Y')
    return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')
def _is_cm(frag):
    v = _IS_CM.get(frag)
    if v is None:
        m = _ICh.MolFromSmiles(frag.replace('[*:1]', '[H]'))
        v = _IEMW(m) if m is not None else float('nan')
        _IS_CM[frag] = v
    return v
def _is_z(spectra):
    its = []
    for s in spectra:
        pm, pi = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        its.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                        ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                        n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    itm = []
    for md in (1, -1):
        grp = [s for s in spectra if s['mode'] == md]
        if not grp:
            continue
        mm, ii = _img([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        itm.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                        ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                        n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    zs, _ = _ISB.logits_el(its); zm, _ = _ISB.logits_el(itm)
    return (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)
_is_t0 = time.time()
for _im, _isub in te.groupby('molecule_id', sort=False):
    ISO_STATS['molecules'] += 1
    if ISO_BUDGET_S is not None and time.time() - _is_t0 > ISO_BUDGET_S:
        ISO_STATS['budget_stop'] += 1
        continue
    _iv = BASE.get(_im) or BASE.get(str(_im))
    if not _iv or len(_iv) < 5:
        continue
    _ismis, _ikeys, _ilm, _iscs, _iforms = _iv[:5]
    _ipar = [s for s, f in zip(_ismis, _iforms) if not str(f).endswith('|gen')][:ISO_K]
    _inms = _isub.nm.values[np.isfinite(_isub.nm.values)]
    if not len(_inms) or not _ipar:
        continue
    _itarget = float(np.median(_inms)); _itol = max(E.cfg.gen_tol_da, _itarget * E.cfg.ppm_win * 1e-6)
    _isp = []
    for r in _isub.itertuples():
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        _isp.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                         mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct, prec=float(r.precursor_mz),
                         ce=float(ce_arr.mean()) if len(ce_arr) else np.nan, ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    try:
        _iz = _is_z(_isp[:16])
    except Exception:
        continue
    _iprods = {}
    for _ps in _ipar:
        _pp = chem.mol_props(_ps)
        if _pp is None:
            continue
        try:
            for _x in _idv.derive(_ps, _itarget - float(_pp[1]), tol=_itol, max_steps=2, max_per_analog=300):
                _iprods.setdefault(_x, 1)
        except Exception:
            pass
        _ipm = _ICh.MolFromSmiles(_ps)
        if _ipm is None:
            continue
        try:
            _ifr = _IMMPA.FragmentMol(_ipm, maxCuts=1, resultsAsMols=False)
        except Exception:
            continue
        _inp = 0
        for _c, _ch in _ifr:
            _pts = _ch.split('.')
            if len(_pts) != 2:
                continue
            _a, _b = _pts
            _big, _small = (_a, _b) if _is_heavy(_a) >= _is_heavy(_b) else (_b, _a)
            if _is_heavy(_small) > 30:
                continue
            _mb = _is_cm(_big)
            if not np.isfinite(_mb):
                continue
            _need = _itarget - _mb + 2 * _IS_MH
            _lo = np.searchsorted(_IS_M, _need - _itol, 'left'); _hi = np.searchsorted(_IS_M, _need + _itol, 'right')
            _bm, _used = None, 0
            for _j in range(_lo, _hi):
                _s2 = _IS_SUB[_j]
                if _s2 == _small:
                    continue
                if _bm is None:
                    _bm = _ICh.MolFromSmiles(_big)
                    if _bm is None:
                        break
                _sm = _ICh.MolFromSmiles(_s2)
                if _sm is None:
                    continue
                try:
                    _pz = _ICh.molzip(_bm, _sm); _ICh.SanitizeMol(_pz); _pss = _ICh.MolToSmiles(_pz)
                except Exception:
                    continue
                if _pss not in _iprods:
                    _iprods[_pss] = 1; _used += 1; _inp += 1
                if _used >= 40 or _inp >= 300:
                    break
            if _inp >= 300:
                break
    if not _iprods:
        continue
    _ips, _ifps = [], []
    for _s in _iprods:
        _f = chem.raw_fingerprint(_s)
        if _f is None:
            continue
        _ips.append(_s); _ifps.append(_f[P.bits].astype(np.float32))
    if not _ips:
        continue
    _ifz = np.stack(_ifps) @ _iz
    _iseen = set(_ikeys) | set(P.key[c] for c in P.window(_itarget, E.cfg.ppm_win))
    _iout, _iofz = [], []
    for _i in np.argsort(-_ifz, kind='stable')[:200]:
        _std = chem.standardize_smiles(_ips[_i])
        if _std is None:
            continue
        _k = chem.score_key(_std)
        if _k is None or _k in _iseen:
            continue
        _p2 = chem.mol_props(_std)
        if _p2 is None or abs(_p2[1] - _itarget) > _itol:
            continue
        _iseen.add(_k); _iout.append(_std); _iofz.append(float(_ifz[_i]))
        if len(_iout) >= ISO_MAX:
            break
    if _iout:
        ISO_BY_MID[str(_im)] = _iout
        ISO_FZ_BY_MID[str(_im)] = _iofz
        ISO_STATS['with_products'] += 1; ISO_STATS['products'] += len(_iout)
print('ISO generator', json.dumps(ISO_STATS), f'{time.time() - _is_t0:.0f}s', flush=True)
'''
