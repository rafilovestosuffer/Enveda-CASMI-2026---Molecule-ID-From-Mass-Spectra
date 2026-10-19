"""expA84: lean engine-1-only NPX kernels that measure engine 1's class-3 generator under alternative configs (CPU).

    .venv/Scripts/python.exe EXP/EXP002/patches/build_genrecall_kernel.py          # builds lib, nospec, dbdrop

Each kernel = the organizer-NPX validation notebook of that mask (build_npx_kernel.build, full 250) with only the cells
engine 1 needs: setup, SMOKE switch, the NPX validation cell (query set, train purge, dbdrop engine-1 pool drop), the
spectrum cache, the v1 engine and the production base-list cell. Engine 2, PubChem, forward models, merge, fusion and
the final cells are dropped (no GPU needed: CPU kernel). After the production base lists (config A = EngineCfg defaults)
the same base-list cell is re-executed with engine 1's generator reconfigured:
  B : gen_n_analog 12, gen_min_sim 0.25, gen_max_total 300                (more analog parents)
  C : B + gen_max_per_parent 120, gen_max_total 450                        (more derivatives per parent)
Per config: molecules with a generated candidate, mean generated count, truth found in the base list / found as a
generated candidate / generated at base rank 1, base top-1 generated (and wrong), base-rank histogram of the truth.
dbdrop (truth purged from pool and library) is the gain side; lib and nospec (truth in the pool) are the cost side
(a generated base top-1 is always wrong there). Base lists per config are saved for CPU replays. Configs fixed 16 Oct
2026 before any run; this measures the generator only, not a submission change.

    .venv/Scripts/python.exe EXP/EXP002/patches/build_genrecall_kernel.py --parents dbdrop   # expA86

expA86 "parents" variant (fixed 16 Oct 2026 ~14:45 UTC, after expA81 and BEFORE any expA84 result): first dumps, per
molecule, engine 1's 100 analogs exactly as Engine.run sees them (official metric key14 of each analog structure,
spectral sim, mass gap, NP-library flag, whether any <= 2-step transform matches the gap) to genparents_analogs.json, so
the analog rank of the truth-producing parents found by expA81 can be measured offline (no labels in the dump). Then
the production base lists (A) and one wide config:
  D : gen_n_analog 30, gen_min_sim 0.15, gen_max_per_parent 60, gen_max_total 600     (parents deep in the analog list)
started only if less than 8 h have elapsed (CPU kernels stop at 12 h).

    .venv/Scripts/python.exe EXP/EXP002/patches/build_genrecall_kernel.py --fpparents dbdrop   # expA88

expA88 "fpparents" variant (fixed 16 Oct 2026 ~15:00 UTC, before any expA84/86 result): no base lists; per molecule the
top 200 library structures by the predicted fingerprint (engine 1's own FP-model logits z: f.z and Tanimoto to
sigmoid(z)) among those whose mass gap is a <= 2-step transform combination -> genparents_fp.json. Tests whether a
structural parent search finds the truth-producing parents that the spectral analog list misses.

    .venv/Scripts/python.exe EXP/EXP002/patches/build_genrecall_kernel.py --fpgen dbdrop lib nospec   # expA89

expA89 "fpgen" variant (fixed 16 Oct 2026 ~17:30 UTC, after the expA88 parent-rank result and the expA84 dbdrop/nospec
numbers, BEFORE any F/G number): the generator itself gets extra parents from the predicted fingerprint (FPGEN_PATCH,
see its header). Configs after the production base lists (A): B (reference, = expA84 B), F = B + 6 fp parents
(<= 150 extra products), G = B + 12 fp parents (<= 300 extra). Same metrics as expA84 plus fp_stats.
"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
KDIR = ROOT / "EXP/EXP002/kernels"
spec = importlib.util.spec_from_file_location("bnk_gen", ROOT / "EXP/EXP002/patches/build_npx_kernel.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)

KEEP = ("'''CASMI26 v4n = v4i", "'''SMOKE switch:", '"""npx validation (EXP002): organizer',
        "'''v1 engine code (the 0.358 model's engine)", "'''v1 engine exactly as in v3.6",
        "'''all molecules -> base lists")
BASE_MARK = "'''all molecules -> base lists"
CONFIGS = [("B_parents12", dict(gen_n_analog=12, gen_min_sim=0.25, gen_max_total=300)),
           ("C_parents12_cap", dict(gen_n_analog=12, gen_min_sim=0.25, gen_max_per_parent=120, gen_max_total=450))]
CONFIGS_PARENTS = [("D_parents30", dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600))]
PARENTS_PRE = r'''# ---- expA86: engine 1's analog list per molecule as Engine.run sees it (report only, no labels)
import json as _pj
from casmi import derive as _pd
_pte = pd.read_parquet(os.path.join(COMP, 'test.parquet'))
_pte['nm'] = chem.neutral_mass(_pte.precursor_mz.values.astype(np.float64), _pte.adduct.values)
_pa, _pt0 = {}, time.time()
for _pmid, _psub in _pte.groupby('molecule_id', sort=False):
    _pnms = _psub.nm.values[np.isfinite(_psub.nm.values)]
    if not len(_pnms):
        _pa[str(_pmid)] = None
        continue
    _ptarget = float(np.median(_pnms))
    _pspec = []
    for r in _psub.itertuples():
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        _pspec.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                           mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct,
                           prec=float(r.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                           ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    _ptol = max(E.cfg.gen_tol_da, _ptarget * E.cfg.ppm_win * 1e-6)
    _prows = []
    for _psid, _psim, _pshift, _pnp in E.analogs(_pspec[:E.cfg.max_query_spectra], _ptarget):
        _pdl = _ptarget - float(L.struct_mass[_psid])
        _prows.append([NPX.canonicalize_smiles_to_ik14(L.struct_smiles[_psid]), round(float(_psim), 4), round(_pdl, 4),
                       bool(_pnp), bool(_pd.matching_transforms(_pdl, tol=_ptol, max_steps=2))])
    _pa[str(_pmid)] = dict(target=_ptarget, analogs=_prows)
_pj.dump(_pa, open('/kaggle/working/genparents_analogs.json', 'w'))
print('GENPARENTS analogs', len(_pa), f'{time.time() - _pt0:.0f}s', flush=True)
'''
FPPAR = r'''# ---- expA88: structural parent search by the predicted fingerprint (report only, no labels)
# For each molecule: z = engine 1's own FP-model logits (as in Engine.run's M channel); every library structure whose
# mass gap to the target is a <= 2-step transform combination (0.004 Da < |gap| <= 450 Da) is scored by
# (a) fz = fp . z (the engine's own f.z score) and (b) the Tanimoto between fp and sigmoid(z); the top 200 by each are
# dumped as metric key14 with score and gap. Offline (harness/gen_parent_rank.py) these lists are intersected with the
# truth-producing parents of expA81.
import json as _fj
from casmi import derive as _fd
from casmi.spectra import merge_spectra as _fmerge
_fcm = np.asarray(sorted(m for c, m in _fd._combos(2)))
_fsm = np.asarray(L.struct_mass, np.float64)
assert len(_fsm) == E.train_fp.shape[0] == len(L.struct_smiles), (len(_fsm), E.train_fp.shape, len(L.struct_smiles))
_fte = pd.read_parquet(os.path.join(COMP, 'test.parquet'))
_fte['nm'] = chem.neutral_mass(_fte.precursor_mz.values.astype(np.float64), _fte.adduct.values)
_fout, _ft0 = {}, time.time()
for _fmid, _fsub in _fte.groupby('molecule_id', sort=False):
    _fnms = _fsub.nm.values[np.isfinite(_fsub.nm.values)]
    if not len(_fnms):
        _fout[str(_fmid)] = None
        continue
    _ftarget = float(np.median(_fnms))
    _fspec = []
    for r in _fsub.itertuples():
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        _fspec.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                           mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct,
                           prec=float(r.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                           ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    _fspec = _fspec[:E.cfg.max_query_spectra]
    _its = []
    for s in _fspec:
        pm, pi = fpnet.prep_peaks(s['mz'], s['it'], s['prec'])
        ce_ok = s['ce'] is not None and not np.isnan(s['ce'])
        _its.append(dict(mz=pm, it=pi, prec=float(s['prec']), adduct_ix=chem.adduct_index(s['adduct']),
                         ce=float(s['ce']) if ce_ok else 0.0, ce_known=1.0 if ce_ok else 0.0,
                         n_merged=min(int(s.get('ce_n', 1)), 8), mode=float(s['mode'])))
    _itm = []
    for md in (1, -1):
        grp = [s for s in _fspec if s['mode'] == md]
        if not grp:
            continue
        mm, ii = _fmerge([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        _itm.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                         ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                         n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    _zs, _ = E.bank.logits_el(_its)
    _zm, _ = E.bank.logits_el(_itm)
    _z = (0.5 * (_zs.mean(0) + _zm.mean(0))).astype(np.float32)
    _pz = (1.0 / (1.0 + np.exp(-np.clip(_z, -30, 30)))).astype(np.float32)
    _gap = _ftarget - _fsm
    _ok = (np.abs(_gap) > 0.004) & (np.abs(_gap) <= 450)
    _cand = np.where(_ok)[0]
    _j = np.clip(np.searchsorted(_fcm, _gap[_cand]), 1, len(_fcm) - 1)
    _near = np.minimum(np.abs(_fcm[_j] - _gap[_cand]), np.abs(_fcm[_j - 1] - _gap[_cand]))
    _ftol = max(E.cfg.gen_tol_da, _ftarget * E.cfg.ppm_win * 1e-6)
    _cand = _cand[_near <= _ftol]
    _fz = np.zeros(len(_cand), np.float32); _ft = np.zeros(len(_cand), np.float32)
    for _s in range(0, len(_cand), 20000):
        _c = _cand[_s:_s + 20000]
        _fp = np.unpackbits(E.train_fp[_c], axis=1)[:, :E.pool.nbits].astype(np.float32)
        _fz[_s:_s + len(_c)] = _fp @ _z
        _in = _fp @ _pz
        _ft[_s:_s + len(_c)] = _in / (_fp.sum(1) + _pz.sum() - _in + 1e-9)
    _rec = {}
    for _name, _sc in (('fz', _fz), ('ptan', _ft)):
        _top = np.argsort(-_sc)[:200]
        _rec[_name] = [[NPX.canonicalize_smiles_to_ik14(L.struct_smiles[int(_cand[k])]), round(float(_sc[k]), 4),
                        round(float(_gap[_cand[k]]), 4)] for k in _top]
    _fout[str(_fmid)] = dict(target=_ftarget, n_scored=int(len(_cand)), **_rec)
_fj.dump(_fout, open('/kaggle/working/genparents_fp.json', 'w'))
print('GENPARENTS fp', len(_fout), f'{time.time() - _ft0:.0f}s', flush=True)
'''
CONFIGS_FPGEN = [("B_parents12", dict(gen_n_analog=12, gen_min_sim=0.25, gen_max_total=300)),
                 ("F_B_fp6", dict(gen_n_analog=12, gen_min_sim=0.25, gen_max_total=300, fp_k=6, fp_max_total=150)),
                 ("G_B_fp12", dict(gen_n_analog=12, gen_min_sim=0.25, gen_max_total=300, fp_k=12, fp_max_total=300))]
# expA95 (fixed 16 Oct 2026 ~19:45 UTC, after D's dbdrop + nospec numbers, BEFORE any F/G/H number): D as reference, and
# H = D + 6 fingerprint parents (<= 150 extra products)
CONFIGS_FPGEN_D = [("D_parents30", dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600)),
                   ("H_D_fp6", dict(gen_n_analog=30, gen_min_sim=0.15, gen_max_per_parent=60, gen_max_total=600,
                                    fp_k=6, fp_max_total=150))]
FPGEN_PATCH = r'''# ---- expA89: extra generator parents from the predicted fingerprint (structural parent search), after the spectral
# parents. FP_K = 0 leaves the hooked v1 generator untouched. Parents: the top FP_K library structures by f.z (engine
# 1's own FP-model logits, as in Engine.run's M channel) among those whose mass gap is a <= 2-step transform combination,
# skipping parents the spectral pass already used. Products go through the verbatim v1 per-product path (hooks_v1
# derive_rec, same filters, same record fields); parent sim = its spectral analog sim when it is among the 100 analogs,
# else 0.0. The FP pass writes no derlog entries, so pool candidates' derivation features are unchanged.
import hooks_v1 as _fh
from casmi import derive as _fdv, frag as _ffr
from casmi.spectra import merge_spectra as _fmg
_FCM = np.asarray(sorted(m for c, m in _fdv._combos(2)))
_FSM = np.asarray(L.struct_mass, np.float64)
assert len(_FSM) == E.train_fp.shape[0] == len(L.struct_smiles), (len(_FSM), E.train_fp.shape, len(L.struct_smiles))
FP_K, FP_MAX = 0, 0
_FPS = dict(sids=[])
_FP_STATS = dict(queries=0, parents=0, products=0)
def _fp_items(spectra):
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
        mm, ii = _fmg([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        itm.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                        ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                        n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    return its, itm
def _fp_parent_sids(spectra, target, k):
    its, itm = _fp_items(spectra)
    if not its or not itm:
        return []
    zs, _ = E.bank.logits_el(its)
    zm, _ = E.bank.logits_el(itm)
    z = (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32)
    gap = target - _FSM
    cand = np.where((np.abs(gap) > 0.004) & (np.abs(gap) <= 450))[0]
    if not len(cand):
        return []
    j = np.clip(np.searchsorted(_FCM, gap[cand]), 1, len(_FCM) - 1)
    near = np.minimum(np.abs(_FCM[j] - gap[cand]), np.abs(_FCM[j - 1] - gap[cand]))
    cand = cand[near <= max(E.cfg.gen_tol_da, target * E.cfg.ppm_win * 1e-6)]
    if not len(cand):
        return []
    fz = np.zeros(len(cand), np.float32)
    for s in range(0, len(cand), 20000):
        c = cand[s:s + 20000]
        fz[s:s + len(c)] = np.unpackbits(E.train_fp[c], axis=1)[:, :E.pool.nbits].astype(np.float32) @ z
    return [int(cand[i]) for i in np.argsort(-fz, kind='stable')[:k]]
_FRUN0, _FGEN0 = E.run, E.generate          # bound Engine.run; hooks_v1 generate_rec installed by V1FE
def _fp_run(spectra, target, *a, **kw):
    _FPS['sids'] = _fp_parent_sids(spectra[:E.cfg.max_query_spectra], target, FP_K) if FP_K else []
    return _FRUN0(spectra, target, *a, **kw)
def _fp_generate(analogs, target, exclude_keys):
    out = _FGEN0(analogs, target, exclude_keys)
    if not _FPS['sids']:
        return out
    cfg = E.cfg
    used = {int(a[0]) for a in [a for a in analogs if a[1] >= cfg.gen_min_sim][:cfg.gen_n_analog]}
    asim = {}
    for a in analogs:
        asim.setdefault(int(a[0]), float(a[1]))
    seen = set(exclude_keys) | {g['key'] for g in out}
    tol = max(cfg.gen_tol_da, target * cfg.ppm_win * 1e-6)
    extra = []
    _FP_STATS['queries'] += 1
    for sid in _FPS['sids']:
        if sid in used or len(extra) >= FP_MAX:
            continue
        _FP_STATS['parents'] += 1
        sim = asim.get(sid, 0.0)
        psmi = L.struct_smiles[sid]
        pfp = np.unpackbits(E.train_fp[sid])[:E.pool.nbits].astype(np.float32)
        delta = target - float(L.struct_mass[sid])
        try:
            prods = _fh.derive_rec(psmi, delta, tol=tol, max_steps=2, max_per_analog=cfg.gen_max_per_parent)
        except Exception:
            prods = []
        for s in prods:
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
            inter = float((fp * pfp).sum()); tan = inter / (fp.sum() + pfp.sum() - inter + 1e-9)
            seen.add(k)
            extra.append(dict(smiles=std, key=k, formula=p[0], mass=p[1], n_heavy=p[2], fp=fp,
                              frags=_ffr.fragments_for_smiles(std), sim=sim, steps=1, tan=tan, parent=sid,
                              raw=s, combo=_fh._COMBO.get((psmi, s))))
            if len(extra) >= FP_MAX:
                break
    _FP_STATS['products'] += len(extra)
    out = out + extra
    E._last_gen = out
    return out
E.run = _fp_run
E.generate = _fp_generate
'''
EVAL = r'''# ---- expA84: engine 1's generator under alternative configs, same masked engine and molecules (report only)
import json as _gj
from casmi.engine import EngineCfg as _GCfg
_glab = pd.read_csv(os.path.join(NPX_STAGE, 'val_labels.csv'), dtype={'molecule_id': str})
_gtruth = {str(m): NPX.canonicalize_smiles_to_ik14(s) for m, s in zip(_glab.molecule_id, _glab.smiles)}
_gkey = {}
def _gk(s):
    if s not in _gkey:
        _gkey[s] = NPX.canonicalize_smiles_to_ik14(s)
    return _gkey[s]
def _geval(B_, tag, secs):
    o = dict(cfg=tag, seconds=round(secs), molecules=0, gen_any=0, truth_base=0, truth_gen=0, truth_gen_top1=0,
             gen_top1=0, gen_top1_wrong=0, rank_hist={})
    ng = []
    for m, v in B_.items():
        smis, forms = list(v[0]), list(v[4])
        t = _gtruth.get(str(m)); o['molecules'] += 1
        g = [i for i, f in enumerate(forms) if str(f).endswith('|gen')]
        ng.append(len(g)); o['gen_any'] += int(bool(g))
        r = next((i for i, s in enumerate(smis) if _gk(s) == t), None)
        top_gen = bool(forms) and str(forms[0]).endswith('|gen')
        o['gen_top1'] += int(top_gen)
        if top_gen and r != 0:
            o['gen_top1_wrong'] += 1
        if r is not None:
            o['truth_base'] += 1
            if str(forms[r]).endswith('|gen'):
                o['truth_gen'] += 1; o['truth_gen_top1'] += int(r == 0)
            k = str(min(r + 1, 26)); o['rank_hist'][k] = o['rank_hist'].get(k, 0) + 1
    o['gen_n_mean'] = round(float(np.mean(ng)), 2) if ng else 0.0
    return o
def _gsave(B_, tag):
    _gj.dump({str(m): [list(v[0]), list(v[1]), float(v[2]), [float(x) for x in v[3]], list(v[4])] for m, v in B_.items()},
             open(f'/kaggle/working/genrecall_base_{tag}.json', 'w'))
GEN_RES = [_geval(BASE, 'A_production', 0)]
_gsave(BASE, 'A_production')
print('GENRECALL', _gj.dumps(GEN_RES[-1]), flush=True)
for _gtag, _gkw in GEN_CONFIGS:
    _gt0 = time.time()
    E.cfg = _GCfg(generate=True, **_gkw)
    exec(BASE_CELL_SRC)                     # the production base-list cell, unchanged; rebuilds BASE
    GEN_RES.append(_geval(BASE, _gtag, time.time() - _gt0))
    _gsave(BASE, _gtag)
    print('GENRECALL', _gj.dumps(GEN_RES[-1]), flush=True)
_gj.dump(dict(mask=NPX_MASK, configs=dict(GEN_CONFIGS), results=GEN_RES), open('/kaggle/working/genrecall.json', 'w'),
         indent=1)
print('GENRECALL DONE', flush=True)
'''


def build(mask, parents=False, fpparents=False, fpgen=False, fpgend=False):
    with tempfile.TemporaryDirectory() as d:
        B.KDIR = Path(d)
        out = B.build(mask, smoke=False)
        nb = json.loads(next(out.glob("*.ipynb")).read_text(encoding="utf-8"))
        meta = json.loads((out / "kernel-metadata.json").read_text(encoding="utf-8"))
    src = lambda c: "".join(c["source"])
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    kept = [c for c in code if any(src(c).startswith(k) for k in KEEP)]
    assert [any(src(c).startswith(k) for c in kept) for k in KEEP] == [True] * len(KEEP), "a needed cell is missing"
    base_src = [src(c) for c in kept if src(c).startswith(BASE_MARK)]
    assert len(base_src) == 1
    if fpparents:                       # expA88 needs no base lists: drop the production base-list cell
        kept = [c for c in kept if not src(c).startswith(BASE_MARK)]
    cells = [dict(cell_type="markdown", metadata={}, source=[
        f"**{'expA88 fingerprint-parents' if fpparents else ('expA95 fingerprint-parent generator on D' if fpgend else ('expA89 fingerprint-parent generator' if fpgen else ('expA86 generator-parents' if parents else 'expA84 generator-recall')))} "
        f"kernel, NPX mask `{mask}` (full 250).** "
        "Engine 1 only (no engine 2 / PubChem / "
        "forward models): production base lists, then the same cell with engine 1's generator reconfigured. "
        "Not a submission kernel."])]
    cells += [dict(c, outputs=[], execution_count=None) for c in kept]
    ev = (f"GEN_CONFIGS = {CONFIGS!r}\nBASE_CELL_SRC = {base_src[0]!r}\n" + EVAL)
    if fpparents:
        ev = FPPAR
    elif fpgen or fpgend:
        loop_old =("for _gtag, _gkw in GEN_CONFIGS:\n    _gt0 = time.time()\n    E.cfg = _GCfg(generate=True, **_gkw)\n"
                    "    exec(BASE_CELL_SRC)                     # the production base-list cell, unchanged; rebuilds BASE\n"
                    "    GEN_RES.append(_geval(BASE, _gtag, time.time() - _gt0))\n")
        loop_new = ("for _gtag, _gkw in GEN_CONFIGS:\n    if time.time() - T0 > 8 * 3600:\n"
                    "        print('GENRECALL SKIP', _gtag, flush=True)\n        continue\n    _gt0 = time.time()\n"
                    "    _gkw = dict(_gkw); FP_K = _gkw.pop('fp_k', 0); FP_MAX = _gkw.pop('fp_max_total', 0)\n"
                    "    for _fk in _FP_STATS:\n        _FP_STATS[_fk] = 0\n"
                    "    E.cfg = _GCfg(generate=True, **_gkw)\n"
                    "    exec(BASE_CELL_SRC)                     # the production base-list cell, unchanged; rebuilds BASE\n"
                    "    GEN_RES.append(dict(_geval(BASE, _gtag, time.time() - _gt0), fp_k=FP_K, fp_stats=dict(_FP_STATS)))\n")
        assert EVAL.count(loop_old) == 1
        ev = (f"GEN_CONFIGS = {(CONFIGS_FPGEN_D if fpgend else CONFIGS_FPGEN)!r}\nBASE_CELL_SRC = {base_src[0]!r}\n" + FPGEN_PATCH
              + EVAL.replace(loop_old, loop_new))
    elif parents:
        guarded = EVAL.replace("for _gtag, _gkw in GEN_CONFIGS:\n",
                               "for _gtag, _gkw in GEN_CONFIGS:\n    if time.time() - T0 > 8 * 3600:\n"
                               "        print('GENRECALL SKIP', _gtag, flush=True)\n        continue\n")
        assert guarded != EVAL
        ev = (f"GEN_CONFIGS = {CONFIGS_PARENTS!r}\nBASE_CELL_SRC = {base_src[0]!r}\n" + PARENTS_PRE + guarded)
    cells.append(dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=ev.splitlines(keepends=True)))
    nb["cells"] = cells
    for i, c in enumerate(cells):
        if c["cell_type"] == "code":
            compile("".join(c["source"]), f"genrecall_{mask}_{i}", "exec")
    kind = "fp" if fpparents else ("fpgend" if fpgend else ("fpgen" if fpgen else ("parents" if parents else "recall")))
    slug = f"enveda-exp002-gen{kind}-{mask}"
    dst = KDIR / f"gen{kind}_{mask}"
    dst.mkdir(parents=True, exist_ok=True)
    (dst / f"{slug}.ipynb").write_text(json.dumps(nb, indent=1), encoding="utf-8")
    meta.update(id=f"{B.OWNER}/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
    meta.pop("machine_shape", None)
    (dst / "kernel-metadata.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return dst


if __name__ == "__main__":
    args = sys.argv[1:]
    par, fpp, fpg, fpd = "--parents" in args, "--fpparents" in args, "--fpgen" in args, "--fpgend" in args
    for m in ([a for a in args if not a.startswith("--")] or ["lib", "nospec", "dbdrop"]):
        print("built", build(m, parents=par, fpparents=fpp, fpgen=fpg, fpgend=fpd))
