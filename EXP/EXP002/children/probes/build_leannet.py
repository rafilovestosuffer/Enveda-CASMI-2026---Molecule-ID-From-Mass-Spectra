"""Lean CPU probe lean-NET (D-2026-10-23-12; NOT a submission candidate): candidates derived from CONFIDENT TEST-SET
NEIGHBOURS (transductive molecular networking), submitted alone.

    .venv/Scripts/python.exe EXP/EXP002/children/probes/build_leannet.py

Kept cells of c053-c027 (byte-identical except child-059's RAW_TOP1 record in the base-list cell): setup, SMOKE switch,
v1 engine code, v1 engine, base lists. Added: one NET cell (child-054's r2b loader -> _RB, then NET_CORE) and the probe
cell. NET_CORE, per test molecule i:
  * merged spectrum per ionisation mode (casmi.spectra.merge_spectra + prep_query, engine 1's SearchCfg defaults);
  * parents = confident test molecules j != i (engine 1's raw top-1 ranker score >= 1.5 or library match >= 0.8),
    structure = j's base-list top-1;
  * edge i <- j when |m_i - mass(parent)| <= 200 Da, m_i - mass(parent structure) matches a <= 2-step casmi.derive rule
    combination within engine 1's generation tolerance max(gen_tol_da, 10 ppm) (24 Oct fix: the first build compared two
    measured masses at 0.003 Da, which drops true sibling pairs), and engine 1's hybrid_sim (mass-shifted entropy
    similarity) between their spectra >= 0.3 (best mode);
  * candidates = casmi.derive(parent, m_i - mass(parent)) standardised / keyed like Engine.generate, mass within
    max(gen_tol_da, 10 ppm), keys of engine 1's base list for i excluded (new answer mass only);
  * order = r2b f.z on i's own spectra (molecule logits as the SWAP cell builds them), top 25.
The submission lists GEN_NET[i] ('CCO' when empty). Rafi account (r2b is a Rafi kernel output).
"""
from __future__ import annotations

import ast
import json
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / "EXP/EXP002/kernels/c053_c027_pcl"
KEEP = ("'''CASMI26 v4n = v4i", "'''SMOKE switch:", "'''v1 engine code (the 0.358 model's engine)",
        "'''v1 engine exactly as in v3.6", "'''all molecules -> base lists")
_t59 = ast.parse((ROOT / "EXP/EXP002/children/child-059/build.py").read_text(encoding="utf-8"))
L59 = {t.id: ast.literal_eval(n.value) for n in _t59.body if isinstance(n, ast.Assign) for t in n.targets
       if getattr(t, "id", None) in ("BASE_MARK", "BASE_INIT", "POOLPOP")}
_t54 = ast.parse((ROOT / "EXP/EXP002/children/child-054/build.py").read_text(encoding="utf-8"))
_NB54 = [ast.literal_eval(n.value) for n in _t54.body if isinstance(n, ast.Assign)
         and any(getattr(t, "id", None) == "NEW_BANK" for t in n.targets)][0]
LOADER = textwrap.dedent(_NB54.split("    bank = fpnet.ModelBank(models, device=dev)\n", 1)[1].replace("{ckpt}", "dfp_v2_r2b_s18000.pt"))
LOADER = (LOADER.replace("bank_O = fpnet.ModelBank([_dfp[0]], device=dev)", "_RB = fpnet.ModelBank([_dfp[0]], device=dev)")
                .replace("print('child-054 DreamsFP-v2:', _dfp[0], type(bank_O.models[0]).__name__, flush=True)",
                         "print('lean-NET r2b ranker:', _dfp[0], type(_RB.models[0]).__name__, flush=True)")
                .replace("n_zE = 0\n", ""))
assert "_RB = fpnet.ModelBank([_dfp[0]]" in LOADER and "bank_O" not in LOADER

NET_CORE = r'''# ---- lean-NET core (D-2026-10-23-12): candidates derived from confident test-set neighbours
from casmi import derive as _ND, spectra as _NSP
NET_MIN_SIM, NET_MAX_DM, NET_TOP1_TH, NET_LIB_TH, NET_RULE_TOL = 0.3, 200.0, 1.5, 0.8, 0.003
_ND.matching_transforms(0.0, NET_RULE_TOL, 2)                 # builds _ND._COMBOS
_NCM = np.sort(np.array([m for _c, m in _ND._COMBOS], np.float64))
def _net_rule(dm, tol):                                       # vectorised: does dm match a <= 2-step rule mass within tol?
    dm = np.asarray(dm, np.float64); p = np.clip(np.searchsorted(_NCM, dm), 1, len(_NCM) - 1)
    return np.minimum(np.abs(_NCM[p] - dm), np.abs(_NCM[p - 1] - dm)) <= tol
def _net_items(spectra):                                      # = the SWAP cell's _sw_items (fpnet-style items)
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
        mm, ii = _NSP.merge_spectra([(s['mz'], s['it']) for s in grp])
        prec = float(np.median([s['prec'] for s in grp]))
        pm, pi = fpnet.prep_peaks(mm, ii, prec)
        ces = [s['ce'] for s in grp if s['ce'] is not None and not np.isnan(s['ce'])]
        ads = [s['adduct'] for s in grp]
        itm.append(dict(mz=pm, it=pi, prec=prec, adduct_ix=chem.adduct_index(max(set(ads), key=ads.count)),
                        ce=float(np.mean(ces)) if ces else 0.0, ce_known=1.0 if ces else 0.0,
                        n_merged=min(sum(max(1, int(s.get('ce_n', 1))) for s in grp), 8), mode=float(md)))
    return its, itm
_NM = {}
for _mid, _sub in te.groupby('molecule_id', sort=False):
    _nms = _sub.nm.values[np.isfinite(_sub.nm.values)]
    if not len(_nms):
        continue
    _sp = []
    for r in _sub.itertuples():                               # spectra exactly as the base-list cell builds them
        ce = r.collision_energy_ev
        ce_arr = np.atleast_1d(np.asarray(ce, dtype=float)) if ce is not None else np.zeros(0)
        _sp.append(dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                        mode=1 if r.ionization_mode == 'positive' else -1, adduct=r.adduct,
                        prec=float(r.precursor_mz), ce=float(ce_arr.mean()) if len(ce_arr) else np.nan,
                        ce_n=int(len(ce_arr)) if len(ce_arr) else 1))
    _q = {}
    for _md in (1, -1):
        _g = [s for s in _sp if s['mode'] == _md]
        if _g:
            _mm, _ii = _NSP.merge_spectra([(s['mz'], s['it']) for s in _g])
            _qm, _qp = _NSP.prep_query(np.asarray(_mm, np.float64), np.asarray(_ii, np.float64), 0.002, 256, 1.0, True)
            _q[_md] = (_qm, _qp, float(np.median([s['prec'] for s in _g])))
    _NM[str(_mid)] = dict(target=float(np.median(_nms)), q=_q, spectra=_sp)
_NP = {}                                                      # confident parents: base-list top-1 of confident molecules
for _mid in _NM:
    _v = BASE.get(_mid) or BASE.get(str(_mid))
    if not _v or not _v[0]:
        continue
    _raw = RAW_TOP1.get(str(_mid)); _lm = float(_v[2]) if len(_v) > 2 else 0.0
    if (_raw is not None and _raw >= NET_TOP1_TH) or _lm >= NET_LIB_TH:
        _pp = chem.mol_props(_v[0][0])
        if _pp is not None:
            _NP[_mid] = (_v[0][0], float(_pp[1]))
_PM = list(_NP); _PT = np.array([_NP[m][1] for m in _PM], np.float64)   # parents' exact structure masses (24 Oct fix)
NET_STATS = dict(molecules=len(_NM), parents=len(_NP), edges=0, targets_with_edges=0, derived=0, kept=0, with_cands=0,
                 ranked_r2b=0)
GEN_NET, NET_EDGES = {}, {}
_rb = globals().get('_RB')
for _i, _di in _NM.items():
    _ti, _qi = _di['target'], _di['q']
    _bv = BASE.get(_i) or BASE.get(str(_i))
    _excl = set(_bv[1]) if (_bv and len(_bv) > 1) else set()
    _tol = max(E.cfg.gen_tol_da, _ti * E.cfg.ppm_win * 1e-6)   # engine 1's generation tolerance
    _ok = np.flatnonzero((np.abs(_ti - _PT) <= NET_MAX_DM) & _net_rule(_ti - _PT, _tol))
    _cands, _edges = {}, []
    for _o in _ok:
        _j = _PM[_o]
        if _j == _i:
            continue
        _qj = _NM[_j]['q']; _s = 0.0
        for _md in (1, -1):
            if _md in _qi and _md in _qj:
                _s = max(_s, float(_NSP.hybrid_sim(_qi[_md][0], _qi[_md][1], _qj[_md][0], _qj[_md][1], 0.01, 20.0,
                                                   _qi[_md][2] - _qj[_md][2])))
        if _s < NET_MIN_SIM:
            continue
        _edges.append((_j, round(_s, 3)))
        _psmi, _pmass = _NP[_j]
        try:
            _prods = _ND.derive(_psmi, _ti - _pmass, tol=_tol, max_steps=2, max_per_analog=300)
        except Exception:
            _prods = []
        NET_STATS['derived'] += len(_prods)
        for _s2 in _prods:
            _std = chem.standardize_smiles(_s2)
            if _std is None:
                continue
            _k = chem.score_key(_std)
            if _k is None or _k in _excl:
                continue
            _p2 = chem.mol_props(_std)
            if _p2 is None or abs(_p2[1] - _ti) > _tol:
                continue
            if _k not in _cands or _cands[_k][1] < _s:
                _cands[_k] = (_std, _s)
    NET_STATS['edges'] += len(_edges); NET_STATS['targets_with_edges'] += int(bool(_edges))
    NET_EDGES[_i] = _edges
    if not _cands:
        continue
    _lst = list(_cands.values())
    _z = None
    if _rb is not None:
        try:
            its, itm = _net_items(_di['spectra'][:E.cfg.max_query_spectra])
            zs, _ = _rb.logits_el(its); zm, _ = _rb.logits_el(itm)
            _z = (0.5 * (zs.mean(0) + zm.mean(0))).astype(np.float32) if (its and itm) else None
        except Exception as _e:
            print('lean-NET logits failed', _i, repr(_e), flush=True)
    if _z is not None:
        _sc = []
        for _std, _s in _lst:
            _f = chem.raw_fingerprint(_std)
            _sc.append(float(_f[E.pool.bits].astype(np.float32) @ _z) if _f is not None else -np.inf)
        _ord = np.argsort(-np.asarray(_sc), kind='stable'); NET_STATS['ranked_r2b'] += 1
    else:                                                     # fallback: parent spectral similarity
        _ord = np.argsort(-np.asarray([s for _, s in _lst]), kind='stable')
    GEN_NET[_i] = [_lst[o][0] for o in _ord][:25]
    NET_STATS['kept'] += len(_cands); NET_STATS['with_cands'] += 1
print('NET_APPLIED', json.dumps(NET_STATS), flush=True)
'''

PROBE = '''# ---- LEAN PROBE lean-NET: network-derived candidates only. NOT a submission candidate.
_lss = pd.read_csv(os.path.join(COMP, 'sample_submission.csv'), dtype=str, keep_default_na=False)
_lrows, _ln = [], 0
for _lm in _lss.molecule_id:
    _out = list(GEN_NET.get(str(_lm)) or [])[:25]
    _ln += int(bool(_out))
    _lrows.append((_lm, ';'.join(_out) if _out else 'CCO'))
_lr = pd.DataFrame(_lrows, columns=['molecule_id', 'smiles'])
assert _lr.molecule_id.is_unique and _lr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25).all()
_lr.to_csv('submission.csv', index=False)
print('LEAN_PROBE_APPLIED', json.dumps(dict(cfg='NET', molecules=len(_lr), with_candidates=_ln)), flush=True)
'''
src = lambda c: "".join(c["source"])
mk = lambda s: dict(cell_type="code", metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb = json.loads(next(SRC_DIR.glob("*.ipynb")).read_text(encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    kept = [dict(c, outputs=[], execution_count=None) for c in code if any(src(c).startswith(k) for k in KEEP)]
    assert [sum(src(c).startswith(k) for c in kept) for k in KEEP] == [1] * len(KEEP), "a needed cell is missing or duplicated"
    bl = [c for c in kept if src(c).startswith(L59["BASE_MARK"])][0]
    bs = src(bl)
    assert bs.count(L59["BASE_INIT"]) == 1 and bs.count(L59["POOLPOP"]) == 1
    bs = bs.replace(L59["BASE_INIT"], L59["BASE_INIT"] + "RAW_TOP1 = {}   # child-059: engine 1's raw top-1 ranker score (class-3 gate)\n")
    bs = bs.replace(L59["POOLPOP"], "    RAW_TOP1[str(mid)] = float(scs[0]) if scs else None   # child-059\n" + L59["POOLPOP"])
    bl["source"] = bs.splitlines(keepends=True)
    cells = ([dict(cell_type="markdown", metadata={}, source=[
        "**LEAN PROBE lean-NET** (CPU, D-2026-10-23-12): candidates derived from confident TEST-SET neighbours "
        "(transductive molecular networking), ranked by our DreamsFP-v2 r2b, submitted alone. Not a submission "
        "candidate. Built from c053-c027 by EXP/EXP002/children/probes/build_leannet.py."])]
             + kept + [mk(LOADER + NET_CORE), mk(PROBE)])
    for c in cells:
        if c["cell_type"] == "code":
            compile("".join(l for l in src(c).splitlines(keepends=True) if not l.lstrip().startswith(("!", "%"))), "c", "exec")
    out_nb = dict(nb, cells=cells)
    meta = json.loads((SRC_DIR / "kernel-metadata.json").read_text())
    slug = "enveda-exp002-probe-lean-net"
    meta.update(id=f"rafiurrahman01/{slug}", title=slug.replace("-", " "), code_file=f"{slug}.ipynb", enable_gpu=False)
    meta.pop("machine_shape", None)
    meta["dataset_sources"] = list(dict.fromkeys(list(meta["dataset_sources"]) + ["ahmedberatozer/casmi26-training-code"]))
    meta["kernel_sources"] = list(dict.fromkeys(list(meta.get("kernel_sources") or []) + ["rafiurrahman01/enveda-exp002-dfp-v2-r2b"]))
    out = ROOT / "EXP/EXP002/kernels/probe_lean_net"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{slug}.ipynb").write_text(json.dumps(out_nb, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("built", out.relative_to(ROOT), "cells", len(cells))


if __name__ == "__main__":
    build()
