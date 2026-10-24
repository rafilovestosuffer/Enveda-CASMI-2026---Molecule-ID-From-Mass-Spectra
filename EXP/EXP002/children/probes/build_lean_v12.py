"""Lean CPU probes V0 / V2 (D-2026-10-24-29; NOT submission candidates): does lab v12's ranker of generated class-3
candidates (expA174) put more true structures first on the real test?

Both probes run lab v12's generator for EVERY molecule, without engine 1's ranking: parents = engine 1's spectral analogs
(EngineCfg defaults: sim >= 0.3, top 6) u six MS2DeepScore parents (plain-torch export, alignment asserted; as lean-ALLRM);
every parent expanded on its own (engine 1's derive path, 60 products per parent; SWAP products per parent, then the 100
best SWAP products by our r2b f.z over all parents); pool-window structures excluded. The submission = each molecule's 25
best generated candidates ('CCO' when none):
  V0: by r2b f.z (paired control);
  V2: by z(r2b f.z within the molecule) + 2 log1p(n_par) + 2 fr_int  (lab v12's selected ranker R2 with r2b in place of D2;
      n_par = distinct parents producing the candidate, fr_int = engine 1's fragment explanation of the query spectra).
    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_lean_v12.py V0|V2
Output: EXP/EXP002/kernels/probe_lean_v0/ or probe_lean_v2/ (Rafi account: r2b and the MS2DeepScore export are Rafi outputs).
"""
import ast
import importlib.util
import json
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CFG = sys.argv[1] if len(sys.argv) > 1 else "V0"
assert CFG in ("V0", "V2"), CFG
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
SRC = next(SRC_DIR.glob("*.ipynb"))
_sa = importlib.util.spec_from_file_location("lean_all", ROOT / "EXP/EXP002/children/probes/build_lean_all.py")
KEEP = ("'''CASMI26 v4n = v4i", "'''SMOKE switch:", "'''v1 engine code (the 0.358 model's engine)", "'''v1 engine exactly as in v3.6")
_t54 = ast.parse((ROOT / "EXP/EXP002/children/child-054/build.py").read_text(encoding="utf-8"))
_nb54 = [ast.literal_eval(n.value) for n in _t54.body if isinstance(n, ast.Assign)
         and any(getattr(t, "id", None) == "NEW_BANK" for t in n.targets)][0]
_ld = textwrap.dedent(_nb54.split("    bank = fpnet.ModelBank(models, device=dev)\n", 1)[1].replace("{ckpt}", "dfp_v2_r2b_s18000.pt"))
_ld = (_ld.replace("bank_O = fpnet.ModelBank([_dfp[0]], device=dev)", "_RB = fpnet.ModelBank([_dfp[0]], device=dev)")
          .replace("print('child-054 DreamsFP-v2:', _dfp[0], type(bank_O.models[0]).__name__, flush=True)",
                   "print('V r2b ranker:', _dfp[0], type(_RB.models[0]).__name__, flush=True)")
          .replace("n_zE = 0\n", ""))
assert "_RB = fpnet.ModelBank([_dfp[0]]" in _ld and "bank_O" not in _ld
_all_src = (ROOT / "EXP/EXP002/children/probes/build_lean_all.py").read_text(encoding="utf-8")
_m0 = _all_src.index("import torch\nfrom casmi.spectra import clean_peaks as _mcl")
_m1 = _all_src.index("_MRUN0, _MGEN0 = E.run, E.generate")
MS2_SETUP = _all_src[_m0:_m1]
assert "def _ms2_parent_sids" in MS2_SETUP and "_rok.mean() > 0.999" in MS2_SETUP

V_CELL = ("# ---- lean probes V0 / V2 (D-2026-10-24-29): lab v12's class-3 generator for every molecule; V0 ranks by r2b f.z, V2 by\n"
          "# lab v12's ranker (z(r2b) + 2 log1p(n_par) + 2 fr_int). Engine 1's ranker is not used. NOT a submission candidate.\n"
          + _ld + MS2_SETUP + r'''from casmi import derive as _vdv, frag as _vfr
from casmi import spectra as _vsp
from casmi.spectra import merge_spectra as _vmg
from rdkit import Chem as _VCh
from rdkit.Chem import rdMMPA as _VMMPA
from rdkit.Chem.Descriptors import ExactMolWt as _VEMW
_VL = pd.read_parquet(find('swaplib.parquet'))
_VS = _VL['sub'].values; _VM = _VL['mass'].values.astype(np.float64)
assert np.all(np.diff(_VM) >= 0)
_VMH = 1.00782503207
_VCM = {}
def _v_heavy(smi):
    s = smi.replace('Cl', 'X').replace('Br', 'Y')
    return sum(1 for ch in s if ch.isalpha() and ch.upper() in 'CNOSPFXYIB' and ch != 'H')
def _v_cm(frag):
    v = _VCM.get(frag)
    if v is None:
        m = _VCh.MolFromSmiles(frag.replace('[*:1]', '[H]'))
        v = _VEMW(m) if m is not None else float('nan')
        _VCM[frag] = v
    return v
def _v_items(spectra):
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
        mm, ii = _vmg([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        itm.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                        ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                        n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    return its, itm
def _v_derive_one(psmi, target, excl):
    cfg = E.cfg; out = []
    tol = max(cfg.gen_tol_da, target * cfg.ppm_win * 1e-6)
    pp = chem.mol_props(psmi)
    if pp is None:
        return out
    try:
        prods = _vdv.derive(psmi, target - float(pp[1]), tol=tol, max_steps=2, max_per_analog=cfg.gen_max_per_parent)
    except Exception:
        prods = []
    seen = set(excl)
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
        seen.add(k)
        out.append((k, std, fp[P.bits].astype(np.float32)))
    return out
def _v_swap_raw_one(psmi, target):
    tol = max(0.004, target * 10e-6)
    prods = []
    pm = _VCh.MolFromSmiles(psmi)
    if pm is None:
        return prods
    try:
        frs = _VMMPA.FragmentMol(pm, maxCuts=1, resultsAsMols=False)
    except Exception:
        return prods
    seen, n_p = set(), 0
    for _core, chains in frs:
        parts = chains.split('.')
        if len(parts) != 2:
            continue
        a_, b_ = parts
        big, small = (a_, b_) if _v_heavy(a_) >= _v_heavy(b_) else (b_, a_)
        if _v_heavy(small) > 30:
            continue
        mb = _v_cm(big)
        if not np.isfinite(mb):
            continue
        need = target - mb + 2 * _VMH
        lo = np.searchsorted(_VM, need - tol, 'left'); hi = np.searchsorted(_VM, need + tol, 'right')
        used, bm = 0, None
        for j in range(lo, hi):
            s2 = _VS[j]
            if s2 == small:
                continue
            if bm is None:
                bm = _VCh.MolFromSmiles(big)
                if bm is None:
                    break
            sm = _VCh.MolFromSmiles(s2)
            if sm is None:
                continue
            try:
                pz = _VCh.molzip(bm, sm); _VCh.SanitizeMol(pz); ps = _VCh.MolToSmiles(pz)
            except Exception:
                continue
            if ps in seen:
                continue
            seen.add(ps); prods.append(ps); used += 1; n_p += 1
            if used >= 40 or n_p >= 200:
                break
        if n_p >= 200:
            break
    return prods
V_RANK = '__RANK__'
_vte = pd.read_parquet(os.path.join(COMP, 'test.parquet'))
_vte['nm'] = chem.neutral_mass(_vte.precursor_mz.values.astype(np.float64), _vte.adduct.values)
# 25 Oct: the first V0 / V2 smokes died with empty logs inside this loop (bisection: setup and model loading complete). Each
# molecule's generation now runs in a forked worker (4 at a time, 600 s alarm per molecule): a native crash or a runaway
# molecule costs that molecule only ('CCO'), and the parent keeps logging. torch (r2b logits, MS2DeepScore) stays in the parent.
# Both probes compute the same features; only the final ordering differs (paired runtime profile).
import concurrent.futures as _vcf, multiprocessing as _vmp, signal as _vsig, resource as _vres
import numba as _vnb
_vnb.config.THREADING_LAYER = 'workqueue'   # fork-safe: torch's OpenMP is live in the parent; no numba parallel region has run yet
_VN = int('__NMOL__')
_vstat = dict(molecules=0, tasks=0, with_cands=0, cands=0, parents_spec=0, parents_ms2=0, logits_failed=0, crashed=0, timeouts=0)
_vtasks = []
for _vm, _vsub in _vte.groupby('molecule_id', sort=False):
    _vstat['molecules'] += 1
    if _VN and _vstat['molecules'] > _VN:
        break
    _nms = _vsub.nm.values[np.isfinite(_vsub.nm.values)]
    if not len(_nms):
        continue
    target = float(np.median(_nms))
    spectra = []
    for r in _vsub.itertuples():
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        spectra.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                            mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct,
                            prec=float(r.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                            ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    sq = spectra[:E.cfg.max_query_spectra]
    try:
        its, itm = _v_items(sq)
        zs, _ = _RB.logits_el(its); zm, _ = _RB.logits_el(itm)
        z = (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32) if (its and itm) else None
    except Exception:
        z = None
    if z is None:
        _vstat['logits_failed'] += 1
        continue
    try:
        ms2 = [int(s) for s in _ms2_parent_sids(sq, target)]
    except Exception:
        ms2 = []
    _vtasks.append((str(_vm), target, sq, z, ms2))
print('V tasks prepared', len(_vtasks), '| molecules', _vstat['molecules'], f'{time.time() - T0:.0f}s | maxrss MB',
      _vres.getrusage(_vres.RUSAGE_SELF).ru_maxrss // 1024, flush=True)


def _v_alarm(signum, frame):
    raise TimeoutError('molecule over 600 s')


def _v_task(task):
    mid, target, sq, z, ms2 = task
    t0 = time.time()
    _vsig.signal(_vsig.SIGALRM, _v_alarm); _vsig.alarm(600)
    try:
        analogs = E.analogs(sq, target)
        spec = [int(a[0]) for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]
        parents = list(dict.fromkeys(spec + ms2))
        win = P.window(target, E.cfg.ppm_win)
        excl = set(P.key[c] for c in win)
        cand = {}
        for p in parents:
            for k, std, fp in _v_derive_one(L.struct_smiles[p], target, excl):
                c = cand.setdefault(k, dict(smiles=std, fp=fp, par=set()))
                c['par'].add(p)
        swr = {}
        for p in parents:
            for ps in _v_swap_raw_one(L.struct_smiles[p], target):
                swr.setdefault(ps, set()).add(p)
        if swr:
            ok_, fps_ = [], []
            for s in swr:
                f = chem.raw_fingerprint(s)
                if f is None:
                    continue
                ok_.append(s); fps_.append(f[P.bits].astype(np.float32))
            if ok_:
                fz = np.stack(fps_) @ z
                tol = max(0.004, target * 10e-6); n_sw = 0
                for i in np.argsort(-fz, kind='stable'):
                    std = chem.standardize_smiles(ok_[i])
                    if std is None:
                        continue
                    k = chem.score_key(std)
                    if k is None or k in excl:
                        continue
                    pr = chem.mol_props(std)
                    if pr is None or abs(pr[1] - target) > tol:
                        continue
                    f2 = chem.raw_fingerprint(std)
                    if f2 is None:
                        continue
                    if k not in cand:
                        if n_sw >= 100:
                            continue
                        cand[k] = dict(smiles=std, fp=f2[P.bits].astype(np.float32), par=set())
                        n_sw += 1
                    cand[k]['par'] |= swr[ok_[i]]
        if not cand:
            return mid, [], dict(spec=len(spec), ms2=len([s for s in ms2 if s not in spec]), cands=0, sec=round(time.time() - t0, 1))
        keys = list(cand)
        f_ = np.array([float(cand[k]['fp'] @ z) for k in keys])
        peaks = []
        for s in sq:
            m_, v_ = _vsp.prep_query(np.asarray(s['mz'], np.float64), np.asarray(s['it'], np.float64), 0.002, 128, 1.0, False)
            if len(m_):
                peaks.append((m_, v_ / v_.max(), s['adduct']))
        fr = np.array([float(_vfr.frag_features(_vfr.fragments_for_smiles(cand[k]['smiles']), peaks)[0]) if peaks else 0.0 for k in keys])
        npar = np.array([len(cand[k]['par']) for k in keys], np.float64)
        zf = (f_ - f_.mean()) / (f_.std() + 1e-9) if len(f_) > 1 else f_ * 0.0
        sc = (zf + 2.0 * np.log1p(npar) + 2.0 * fr) if V_RANK == 'R2' else f_
        order = np.argsort(-sc, kind='stable')
        return mid, [cand[keys[i]]['smiles'] for i in order[:25]], dict(spec=len(spec), ms2=len([s for s in ms2 if s not in spec]),
                                                                        cands=len(keys), sec=round(time.time() - t0, 1))
    except TimeoutError:
        return mid, None, dict(timeout=1, sec=round(time.time() - t0, 1))
    finally:
        _vsig.alarm(0)


_vrows, _vtries, _vpend, _vdone = {}, {}, list(_vtasks), 0
_VCTX = _vmp.get_context('fork')
while _vpend:
    batch, _vpend = _vpend, []
    try:
        with _vcf.ProcessPoolExecutor(max_workers=4, mp_context=_VCTX) as _vex:
            futs = {_vex.submit(_v_task, tk): tk for tk in batch}
            for f in _vcf.as_completed(futs):
                tk = futs[f]
                try:
                    mid, lst, st = f.result()
                except _vcf.process.BrokenProcessPool:
                    _vtries[tk[0]] = _vtries.get(tk[0], 0) + 1
                    if _vtries[tk[0]] < 2:
                        _vpend.append(tk)
                    else:
                        _vstat['crashed'] += 1
                        print('V molecule crashed twice -> CCO', tk[0], flush=True)
                    continue
                _vdone += 1
                if lst is None:
                    _vstat['timeouts'] += 1
                elif lst:
                    _vrows[mid] = lst; _vstat['with_cands'] += 1; _vstat['cands'] += st.get('cands', 0)
                _vstat['parents_spec'] += st.get('spec', 0); _vstat['parents_ms2'] += st.get('ms2', 0)
                if _VN or _vdone % 20 == 0 or _vdone == len(_vtasks):
                    print('V done', _vdone, '/', len(_vtasks), mid, json.dumps(st), f'{time.time() - T0:.0f}s', flush=True)
    except Exception as _vx:
        print('V pool error', repr(_vx), flush=True)
        _pids = {x[0] for x in _vpend}
        for tk in batch:
            if tk[0] not in _vrows and _vtries.get(tk[0], 0) < 2 and tk[0] not in _pids:
                _vtries[tk[0]] = _vtries.get(tk[0], 0) + 1; _vpend.append(tk); _pids.add(tk[0])
_vstat['tasks'] = len(_vtasks)
_lss = pd.read_csv(os.path.join(COMP, 'sample_submission.csv'), dtype=str, keep_default_na=False)
_lr = pd.DataFrame([(m, ';'.join(_vrows[str(m)]) if _vrows.get(str(m)) else 'CCO') for m in _lss.molecule_id], columns=['molecule_id', 'smiles'])
assert _lr.molecule_id.is_unique and _lr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25).all()
_lr.to_csv('submission.csv', index=False)
print('LEAN_PROBE_APPLIED', json.dumps(dict(cfg='__CFG__', rank=V_RANK, **_vstat)), flush=True)
''')
MSG = {"V0": "exp002 PROBE lean-V0: lab v12's class-3 generator (spectral u MS2DeepScore parents, per-parent derive + SWAP) for every molecule, r2b order; paired control for lean-V2 (D-2026-10-24-29). Not a final pick.",
       "V2": "exp002 PROBE lean-V2: lean-V0's candidates ranked by lab v12's ranker (z(r2b) + 2 log1p(n_par) + 2 fr_int); V2 - V0 = the real-test effect of the ranker (D-2026-10-24-29). Not a final pick."}
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
nb = json.loads(SRC.read_text(encoding="utf-8"))
code = [c for c in nb["cells"] if c["cell_type"] == "code"]
kept = [c for c in code if any(src(c).startswith(k) for k in KEEP)]
assert [sum(src(c).startswith(k) for c in kept) for k in KEEP] == [1] * len(KEEP), "a needed cell is missing or duplicated"
lean = dict(nb, cells=[dict(cell_type="markdown", metadata={}, source=[f"**LEAN PROBE {CFG}** (D-2026-10-24-29): {MSG[CFG]} "
                                                                     "Built from c053-c027 by EXP/EXP002/children/probes/build_lean_v12.py."])]
            + [dict(c, outputs=[], execution_count=None) for c in kept])
NMOL = sys.argv[2] if len(sys.argv) > 2 else "0"
lean["cells"].append(mk(V_CELL.replace("__RANK__", "R2" if CFG == "V2" else "r2b").replace("__CFG__", CFG).replace("__NMOL__", NMOL)))
for c in lean["cells"]:
    if c["cell_type"] == "code":
        compile("".join(l for l in src(c).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))), "cell", "exec")
meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
slug = f"enveda-exp002-probe-lean-{CFG.lower()}"
meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
meta.pop("machine_shape", None)
meta["dataset_sources"] = list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-training-code", "rafiurrahman01/enveda-swaplib"]))
meta["kernel_sources"] = list(dict.fromkeys(list(meta.get("kernel_sources") or []) + ["rafiurrahman01/enveda-exp002-dfp-v2-r2b",
                                                                                     "rafiurrahman01/enveda-exp002-ms2ds-export"]))
out = ROOT / "EXP/EXP002/kernels" / f"probe_lean_{CFG.lower()}"
out.mkdir(parents=True, exist_ok=True)
(out / f"{slug}.ipynb").write_text(json.dumps(lean, indent=1, ensure_ascii=False), encoding="utf-8")
(out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
(out / "message.txt").write_text(MSG[CFG], encoding="utf-8")
print("built", out.relative_to(ROOT), meta["id"], "cells", len(lean["cells"]), "| kernel_sources", meta["kernel_sources"])
