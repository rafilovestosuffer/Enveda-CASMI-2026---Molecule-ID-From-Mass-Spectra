"""SWAP generator cell for production-lineage notebooks (D-2026-10-20-07): after engine 1's own generator (config D),
extra generated candidates by substituent replacement on the same spectral parents, ranked by DreamsFP D2 f.z.

SWAP_CELL is inserted right after the v1 engine cell (where gen_patch's FP_PATCH goes). It wraps Engine.run (to compute
the molecule's D2 logits) and Engine.generate (to append the SWAP products) exactly the way FP_PATCH does, and every
product goes through Engine.generate's verbatim per-product path (standardize, score key, exclude pool-window / already
generated keys, mass re-check, raw_fingerprint[pool bits], fragments, Tanimoto to the parent), record fields as
hooks_v1 (raw smiles, combo=None: no rule). Products: for each parent (spectral analogs, sim >= gen_min_sim, top
gen_n_analog) and each single cut (rdMMPA maxCuts=1, smaller side <= 30 heavy atoms replaced), every library substituent
(swaplib.parquet, the rhrh kernel output enveda-exp002-swaplib) whose capped mass puts the product within the
generator's tolerance of the target; <= 40 per cut, <= 200 per parent, <= 1,500 per molecule; ranked by D2 f.z; the
first SW_MAX accepted products are kept. Identical in logic to EXP/EXP002/dreamsfp/genlab_swap.py (the lab), without
the lab's truth exclusion (no labels at inference).
"""

SWAP_CELL = r'''# ---- SWAP generator (D-2026-10-20-07): substituent replacement on engine 1's spectral parents, ranked by D2 f.z
import hooks_v1 as _sh
from casmi import frag as _sfr
from casmi.spectra import merge_spectra as _smg
from rdkit import Chem as _SCh
from rdkit.Chem import rdMMPA as _SMMPA
from rdkit.Chem.Descriptors import ExactMolWt as _SEMW
_swd2 = sorted(glob.glob('/kaggle/input/**/dreamsfp_d2.pt', recursive=True))
assert _swd2, 'dreamsfp_d2.pt not attached'
sys.path.insert(0, os.path.dirname(_swd2[0]))
import dreams_model as _swdm
_swdm.patch_fpnet_load_model()
_SWB = fpnet.ModelBank([_swd2[0]], device=dev)
_SWL = pd.read_parquet(find('swaplib.parquet'))
_SWS_SUB = _SWL['sub'].values; _SWS_M = _SWL['mass'].values.astype(np.float64)
assert np.all(np.diff(_SWS_M) >= 0)
_SW_MH = 1.00782503207
SW_MAX = 100
SW_TIERED = globals().get('SW_TIERED', False)   # True: products stashed (SW_BY_TARGET), not ranked by engine 1
SW_BY_TARGET = {}
SW_FZ_BY_TARGET = {}
_SW_LAST = []
_SW_LAST_FZ = []
SW_N_PARENTS = globals().get('SW_N_PARENTS')     # None: engine 1's own gen_n_analog / gen_min_sim
SW_MIN_SIM = globals().get('SW_MIN_SIM')
SW_BUDGET_S = globals().get('SW_BUDGET_S')       # None: no time budget
_SW_T = dict(used=0.0)
_SW_STATS = dict(queries=0, products=0)
_SWZ = dict(z=None)
_SW_CM = {}
print('SWAP generator: library', len(_SWL), 'D2', type(_SWB.models[0]).__name__, 'max', SW_MAX, flush=True)
def _sw_heavy(smi):
    s = smi.replace('Cl', 'X').replace('Br', 'Y')
    return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')
def _sw_cm(frag):
    v = _SW_CM.get(frag)
    if v is None:
        m = _SCh.MolFromSmiles(frag.replace('[*:1]', '[H]'))
        v = _SEMW(m) if m is not None else float('nan')
        _SW_CM[frag] = v
    return v
def _sw_items(spectra):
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
        mm, ii = _smg([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        itm.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                        ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                        n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    return its, itm
_SRUN0, _SGEN0 = E.run, E.generate          # bound Engine.run; hooks_v1 generate_rec installed by V1FE
def _sw_run(spectra, target, *a, **kw):
    try:
        its, itm = _sw_items(spectra[:E.cfg.max_query_spectra])
        zs, _ = _SWB.logits_el(its); zm, _ = _SWB.logits_el(itm)
        _SWZ['z'] = (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32) if (its and itm) else None
    except Exception as _swe:
        _SWZ['z'] = None
    return _SRUN0(spectra, target, *a, **kw)
def _sw_generate(analogs, target, exclude_keys):
    out = _SGEN0(analogs, target, exclude_keys)
    z = _SWZ['z']
    if z is None or not analogs:
        return out
    if SW_BUDGET_S is not None and _SW_T['used'] > SW_BUDGET_S:
        return out
    _sw_t0 = time.time()
    cfg = E.cfg
    tol = max(cfg.gen_tol_da, target * cfg.ppm_win * 1e-6)
    parents = [a for a in analogs if a[1] >= (cfg.gen_min_sim if SW_MIN_SIM is None else SW_MIN_SIM)][:(cfg.gen_n_analog if SW_N_PARENTS is None else SW_N_PARENTS)]
    prods = {}
    for sid, sim, _shift, _np in parents:
        pm = _SCh.MolFromSmiles(L.struct_smiles[sid])
        if pm is None:
            continue
        try:
            frs = _SMMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
        except Exception:
            continue
        n_p = 0
        for _core, chains in frs:
            parts = chains.split('.')
            if len(parts) != 2:
                continue
            a_, b_ = parts
            big, small = (a_, b_) if _sw_heavy(a_) >= _sw_heavy(b_) else (b_, a_)
            if _sw_heavy(small) > 30:
                continue
            mb = _sw_cm(big)
            if not np.isfinite(mb):
                continue
            need = target - mb + 2 * _SW_MH
            lo = np.searchsorted(_SWS_M, need - tol, 'left'); hi = np.searchsorted(_SWS_M, need + tol, 'right')
            used, bm = 0, None
            for j in range(lo, hi):
                s2 = _SWS_SUB[j]
                if s2 == small:
                    continue
                if bm is None:
                    bm = _SCh.MolFromSmiles(big)
                    if bm is None:
                        break
                sm = _SCh.MolFromSmiles(s2)
                if sm is None:
                    continue
                try:
                    pz = _SCh.molzip(bm, sm); _SCh.SanitizeMol(pz); ps = _SCh.MolToSmiles(pz)
                except Exception:
                    continue
                if ps in prods:
                    continue
                prods[ps] = (int(sid), float(sim)); used += 1; n_p += 1
                if used >= 40 or n_p >= 200:
                    break
            if n_p >= 200:
                break
        if len(prods) >= 1500:
            break
    _SW_STATS['queries'] += 1
    if not prods:
        _SW_T['used'] += time.time() - _sw_t0
        return out
    ps_ = [s for s in prods]
    fps_, ok_ = [], []
    for s in ps_:
        f = chem.raw_fingerprint(s)
        if f is None:
            continue
        fps_.append(f[E.pool.bits].astype(np.float32)); ok_.append(s)
    if not ok_:
        _SW_T['used'] += time.time() - _sw_t0
        return out
    fz = np.stack(fps_) @ z
    seen = set(exclude_keys) | {g['key'] for g in out}
    extra = []
    for i in np.argsort(-fz, kind='stable'):
        s = ok_[i]
        std = chem.standardize_smiles(s)
        if std is None:
            continue
        k = chem.score_key(std)
        if k is None or k in seen:
            continue
        p = chem.mol_props(std)
        if p is None or abs(p[1] - target) > tol:
            continue
        fp = chem.raw_fingerprint(std)
        if fp is None:
            continue
        fp = fp[E.pool.bits].astype(np.float32)
        sid, sim = prods[s]
        pfp = np.unpackbits(E.train_fp[sid])[:E.pool.nbits].astype(np.float32)
        inter = float((fp * pfp).sum()); tan = inter / (fp.sum() + pfp.sum() - inter + 1e-9)
        seen.add(k)
        extra.append(dict(smiles=std, key=k, formula=p[0], mass=p[1], n_heavy=p[2], fp=fp,
                          frags=_sfr.fragments_for_smiles(std), sim=sim, steps=1, tan=tan, parent=sid, raw=s, combo=None))
        if len(extra) >= SW_MAX:
            break
    _SW_STATS['products'] += len(extra)
    _SW_T['used'] += time.time() - _sw_t0
    if SW_TIERED:
        _SW_LAST[:] = [x['smiles'] for x in extra]
        _SW_LAST_FZ[:] = [float(np.dot(x['fp'], z)) for x in extra]
        return out
    out = out + extra
    E._last_gen = out
    return out
E.run = _sw_run
E.generate = _sw_generate
if SW_TIERED:
    _V_RUN0 = V.run
    def _sw_v_run(spectra, target, *a, **kw):
        _SW_LAST[:] = []; _SW_LAST_FZ[:] = []
        r = _V_RUN0(spectra, target, *a, **kw)
        SW_BY_TARGET[round(float(target), 5)] = list(_SW_LAST)
        SW_FZ_BY_TARGET[round(float(target), 5)] = list(_SW_LAST_FZ)
        return r
    V.run = _sw_v_run
'''
