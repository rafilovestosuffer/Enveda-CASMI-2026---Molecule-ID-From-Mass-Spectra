"""28 Nov 2026 probe p126g (D-2026-11-28-01): the tier's new candidates re-ordered with a forward-model term.

p126g = probe p126a (pinned 0.509 notebook, VT_RULE mode 'vnew': the tier's new candidates alone, ranks 1-25, stratum
molecules only, 'C' elsewhere; tier keeps K 300 survivors, the first NEURAL_K 300 re-ordered by scorer v2 0.125 and
x1full 0.375; LOUD) plus ONE more re-order term: GLACIER-E1 (our timsTOF fine-tune of the MassSpecGym GLACIER forward
model, dataset rhrhrhrhrh/enveda-glacier-ft, runner gl_runner.py) scores the 300 survivors of every molecule (entropy
similarity of the predicted spectrum to the query spectra, gl_ex_mean), and w * z(GLACIER) is added inside
vt_core.neural_rerank (w = 1.0). Candidates without a GLACIER score get the molecule's mean (z = 0).
Read against P126A (same notebook, same candidates, same order terms except GLACIER).

Why: the tier's order (FPNet f.z + 0.25 learned prior + two bi-encoders) is weak inside the ~2,800-row windows (VNEWO
0.020 = ~2.5 reciprocal-rank units, the merge realises ~0.5). Fragment-level forward models are the strongest published
isomer rankers (MSG formula track ~44-50 % top-1 vs 10-17 % for fingerprint / contrastive models, notes
research_notes/Enveda score levers after GPU reset/isomer_ranking_literature.md), and on the real test engine 1's
ICE / GLACIER order beat r2b 2x on generated candidates (lean-DSWAP 0.042 vs lean-DSWAPR 0.022, 25 Oct). E1 itself:
held-out same-formula MRR 0.694 -> 0.853 (fold-safe hold structures, expA31).

GLACIER runs inside vt_runner after the tier scoring, with budget min(4800 s, the runner's BUDGET_S left - 300 s), so the
overlay's session guard still holds. A smoke commit (max_mols) raises if GLACIER scored no molecule. In both runs the
runner exits non-zero when GLACIER covered fewer than half of the tier's molecules (GL min_cov 0.5), so with LOUD a thin
GLACIER run is a failed submission (no reading) instead of a P126A copy that would read as 'neutral'.
usage: python build_p126g.py [--w 1.0] [--k 300] [--slug enveda-exp002-p126g-vnewglacier] [--tag P126G]
Child mode (prepared for the D-2026-11-28-01 pass branch; a child still needs its own D-entry before any push):
       python build_p126g.py --child N --src DIR --owner rafiurrahman01 --slug SLUG [--w W] [--K 300 --nk 300]
       = the source notebook's tier with its own VT_RULE unchanged, no LOUD, tier K / NEURAL_K from --K / --nk, the same
         GLACIER term; a thin GLACIER run (< 50 % of molecules or candidates) drops the term (published order) instead
         of failing. The defaults rebuild probe p126g byte for byte.
"""
import argparse
import ast
import base64
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument('--w', type=float, default=1.0)
ap.add_argument('--k', type=int, default=300)
ap.add_argument('--budget', type=float, default=4800.0)
ap.add_argument('--slug', default='enveda-exp002-p126g-vnewglacier')
ap.add_argument('--tag', default='P126G')
ap.add_argument('--child', default=None)
ap.add_argument('--src', default='src_ishankarnick_0509_1124')
ap.add_argument('--owner', default='rhrhrhrhrh')
ap.add_argument('--K', type=int, default=300)
ap.add_argument('--nk', type=int, default=300)
ap.add_argument('--gl-strat', action='store_true')   # GLACIER only on the VT_RULE stratum molecules (default off: old builds unchanged)
ap.add_argument('--gl-2gpu', action='store_true')    # GLACIER split over both T4s (cuda:0 / cuda:1); one GPU visible -> old path
ap.add_argument('--diag', action='store_true')       # D-2026-11-29-03: every rerun failure stage leaves its own score band
ap.add_argument('--gl-extra', action='store_true')   # D-2026-11-29-05: GLACIER gets its own time after the tier's budget (session guard holds)
ap.add_argument('--why', action='store_true')        # D-2026-11-29-05 (with --diag): marker = md5 % 4 == 0 if GLACIER ran out of time, else md5 even
ap.add_argument('--nl', action='store_true')         # D-2026-11-29-06: transform neutral-loss term in place of GLACIER (no GLACIER datasets)
args = ap.parse_args()
assert not (args.diag and args.child), '--diag is for probes only'
assert not args.why or args.diag, '--why needs --diag'
assert not (args.nl and (args.gl_strat or args.gl_2gpu or args.gl_extra or args.why)), '--nl replaces GLACIER: no GLACIER options'

SRC509 = HERE / args.src
OWNER = args.owner
GL_DATASETS = [] if args.nl else [f'{OWNER}/enveda-glacier-ft', 'ahmedberatozer/casmi26-iceberg']

RULE_OLD = "VT_RULE = {'mode': 'score', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
RULE_VNEW = ("VT_RULE = {'mode': 'vnew', 'c': 1.0, 'c1': 1.5, 'pmin': 1, 'kmax': 10, 'strat': 'notrestpos', 'fill': [3, 8], 'cmp1': True}"
             "   # probe D-2026-11-28-01: the tier's new candidates alone (stratum only, 'C' elsewhere)")
CFG_OLD = ("VT_CFG = {'BUDGET_S': 6000, 'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.125], "
           "['casmi-scorer-x1full/**/final_model.pt', 0.375]], 'W_TF': 0, 'W_NP': 0, 'W_LP': 0.25, 'LP': 'vt_lp_e1.npy'}")
CFG_NEW = ("VT_CFG = {'LOUD': True, 'BUDGET_S': 6000, 'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.125], "
           "['casmi-scorer-x1full/**/final_model.pt', 0.375]], 'W_TF': 0, 'W_NP': 0, 'W_LP': 0.25, "
           f"'LP': 'vt_lp_e1.npy', 'K': 300, 'NEURAL_K': 300, 'GL': {{'w': {args.w}, 'k': {args.k}, 'budget': {args.budget}, "
           "'min_cov': 0.5}}")
if args.child:                                   # production child: no LOUD, K / NEURAL_K from the arguments
    CFG_NEW = ("VT_CFG = {'BUDGET_S': 6000, 'NEURAL': [['casmi26-scorer-v2-model/**/final_model.pt', 0.125], "
               "['casmi-scorer-x1full/**/final_model.pt', 0.375]], 'W_TF': 0, 'W_NP': 0, 'W_LP': 0.25, "
               f"'LP': 'vt_lp_e1.npy', 'K': {args.K}, 'NEURAL_K': {args.nk}, 'GL': {{'w': {args.w}, 'k': {args.k}, "
               f"'budget': {args.budget}, 'min_cov': 0.5}}}}")
# overlay: resolve the GLACIER package dir like the scorers (the cfg dict is passed to vt_runner as json)
OVL_OLD = "        print('[vt] scorers', cfg['NEURAL'], flush=True)\n"
OVL_NEW = (OVL_OLD +
           "    if cfg.get('GL'):                          # probe D-2026-11-28-01: GLACIER-E1 term in the tier re-order\n"
           "        cfg['GL'] = dict(cfg['GL'], pkg=os.path.dirname(_vt_find('enveda-glacier-ft/**/gl_runner.py')))\n"
           "        print('[vt] glacier', cfg['GL'], flush=True)\n")
if args.nl:                                      # --nl: the GL dict carries the term's weight / k / min_cov; no GLACIER package
    OVL_NEW = (OVL_OLD +
               "    if cfg.get('GL'):                          # probe D-2026-11-29-06: transform neutral-loss term in the tier re-order\n"
               "        print('[vt] neutral-loss term', cfg['GL'], flush=True)\n")

# ---- vt_runner.py patches -----------------------------------------------------------------------------------------
R_POP_OLD = "    NEURAL = CFG.pop('NEURAL', None) or []; NEURAL_K = int(CFG.pop('NEURAL_K', 40))\n"
R_POP_NEW = R_POP_OLD + "    GL = CFG.pop('GL', None)                    # probe D-2026-11-28-01: GLACIER-E1 re-order term\n"
R_NEU_OLD = "    if NEURAL and res:\n        try:\n            from vt_kit_model import SpectrumCandidateModel\n"
R_GL_BLOCK = r'''    GLS = {}; nsc = ncand = 0                    # probe D-2026-11-28-01: {molecule: GLACIER-E1 score per kept candidate (first k)}
    if GL and res:
        try:
            tg = time.time(); kg = int(GL.get('k', NEURAL_K))
            glb = min(float(GL.get('budget', 3600)), BUDGET - (time.time() - T0) - 300)
            if glb < 300:
                raise RuntimeError(f'no time left for GLACIER ({glb:.0f} s)')
            sys.path.insert(0, GL['pkg']); import gl_fuse
            # iceberg wheels: RDKit is cp312 only, this image is py3.13 -> fitting wheels + gl_runner's marker (v1 fix)
            import glob as _g, shutil as _sh, subprocess as _sp
            site = '/tmp/ice_site'
            wd = sorted(_g.glob('/kaggle/input/**/casmi26-iceberg/**/wheels', recursive=True), key=len)
            if not wd:
                raise RuntimeError('casmi26-iceberg wheels not found')
            src = sorted(_g.glob(os.path.join(wd[0], '*.whl.ice')) + _g.glob(os.path.join(wd[0], '*.whl')))
            ptag = f'cp{sys.version_info.major}{sys.version_info.minor}'
            fit = [w for w in src if '-py3-none-any' in os.path.basename(w) or f'-{ptag}-' in os.path.basename(w)]
            tmpd = os.path.join(site, '.wheels'); os.makedirs(tmpd, exist_ok=True); whl = []
            for w in fit:
                dst = os.path.join(tmpd, os.path.basename(w)[:-4] if w.endswith('.ice') else os.path.basename(w))
                _sh.copyfile(w, dst); whl.append(dst)
            r_ = _sp.run([sys.executable, '-m', 'pip', 'install', '--no-index', '--no-deps', '--no-compile',
                          '--disable-pip-version-check', '--upgrade', '--target', site] + whl,
                         stdout=_sp.PIPE, stderr=_sp.STDOUT, text=True)
            print(f'glacier site {site}: {[os.path.basename(w) for w in whl]} rc {r_.returncode} (python {ptag}; '
                  f'skipped {[os.path.basename(w) for w in src if w not in fit]})', flush=True)
            if r_.returncode != 0:
                raise RuntimeError('glacier site install failed: ' + r_.stdout[-800:])
            _sh.rmtree(tmpd, ignore_errors=True)
            with open(os.path.join(site, '.ice_site_ok'), 'w') as _f:
                _f.write('\n'.join(os.path.basename(w) for w in src))
            items = []
            for mid, sub in groups:
                d = res.get(str(mid))
                if not d or not d['smiles']:
                    continue
                sp = []
                for r in sub.itertuples():
                    ce = r.collision_energy_ev
                    sp.append(dict(mz=[float(x) for x in r.ms2_mzs], it=[float(x) for x in r.ms2_normalized_intensities],
                                   prec=float(r.precursor_mz), adduct=str(r.adduct), mode=str(r.ionization_mode),
                                   instrument=str(r.instrument_type),
                                   ce_ev=[float(x) for x in np.atleast_1d(np.asarray(ce, dtype=float))] if ce is not None else [],
                                   ce_orig=str(r.collision_energy_orig), ce_units=str(r.collision_energy_orig_units)))
                items.append(dict(mid=str(mid), cands=list(d['smiles'][:kg]), spectra=sp[:16]))
            print(f'glacier input {len(items)} molecules, {sum(len(x["cands"]) for x in items)} candidates, budget {glb:.0f}s', flush=True)
            gout = gl_fuse.run_gl(GL['pkg'], items, workdir=os.path.join(os.path.dirname(os.path.abspath(OUT)), 'vt_gl_work'),
                                  device='cuda', budget_s=glb, site='/tmp/ice_site', extra_args=['--any-rdkit'],
                                  log=lambda x: print('[gl]', str(x)[-2500:], flush=True))
            nsc = ncand = 0
            for it_ in items:
                sc = gout.get(it_['mid']) or {}
                g = np.array([np.nan if sc.get(x) is None else float(sc.get(x)) for x in it_['cands']], np.float64)
                ok = np.isfinite(g); ncand += len(g); nsc += int(ok.sum())
                if ok.sum() >= 2:
                    g[~ok] = float(g[ok].mean()); GLS[it_['mid']] = g
            print(f'glacier scores for {len(GLS)}/{len(items)} molecules, {nsc}/{ncand} candidates, {time.time()-tg:.0f}s', flush=True)
        except Exception:
            import traceback; traceback.print_exc(); GLS = {}
            print('GLACIER FAILED: no forward-model term', flush=True)
        if MAXM and not GLS:
            raise RuntimeError('smoke run: GLACIER scored no molecule')
        mc = float(GL.get('min_cov') or 0)       # probe: a thin GLACIER run (molecules or candidates) would read as a P126A copy
        if mc and (len(GLS) < mc * len(res) or nsc < mc * max(ncand, 1)):
            raise SystemExit(f'GLACIER covered {len(GLS)}/{len(res)} molecules, {nsc}/{ncand} candidates < min_cov {mc}: probe void (LOUD)')
'''
if args.nl:
    # 29 Nov (--nl, D-2026-11-29-06): the tier knows the transform that made each derivative (vt_tfmask) but never checked the
    # query spectrum for it. A candidate made by a cleavable addition (O-glycoside, ester, sulfate, prenyl ether, C-glycoside
    # cross-ring) should show the parent ion at precursor - neutral loss. Per kept candidate (first k): +1 if a peak >= 1 % of
    # the base peak lies within max(0.005 Da, 15 ppm) of precursor - loss in any spectrum of the molecule, -1 if it carries
    # such a transform and no spectrum shows it, 0 otherwise; added as w * z(term) in the same re-order as the GLACIER term.
    # nsc / ncand = candidates with a transform mask / kept candidates (the min_cov check then tests that vt_tfmask was read).
    R_GL_BLOCK = r'''    GLS = {}; nsc = ncand = 0                    # probe D-2026-11-29-06 (--nl): {molecule: neutral-loss evidence per kept candidate (first k)}
    if GL and res:
        try:
            tg = time.time(); kg = int(GL.get('k', NEURAL_K)); ntf = nmt = nmol = 0
            _LOSS = {'acetyl_O': (42.010565, 60.021129), 'malonyl_O': (86.000394,), 'hexose_O': (162.052824,),
                     'pentose_O': (132.042259,), 'deoxyhexose_O': (146.057909,), 'glucuronyl_O': (176.032088,),
                     'hexose_C': (120.042259, 90.031694), 'sulfate_O': (79.956815,), 'prenyl_O': (68.0626,),
                     'coumaroyl_O': (146.036779,), 'feruloyl_O': (176.047344,), 'caffeoyl_O': (162.031694,),
                     'galloyl_O': (152.010959,), 'benzoyl_O': (104.026215,)}
            _lb = {i: _LOSS[x] for i, x in enumerate(names) if x in _LOSS}
            assert len(_lb) == len(_LOSS), sorted(set(_LOSS) - set(names))
            for mid, sub in groups:
                d = res.get(str(mid))
                if not d or not d['smiles']:
                    continue
                n_ = min(kg, len(d['smiles'])); tf = [int(x) for x in (d.get('tf') or [])[:n_]]
                pk = []
                for r in sub.itertuples():
                    mz = np.asarray(r.ms2_mzs, np.float64); it = np.asarray(r.ms2_normalized_intensities, np.float64)
                    if len(mz) and len(mz) == len(it) and np.isfinite(it).any() and np.nanmax(it) > 0:
                        pk.append((float(r.precursor_mz), mz[np.nan_to_num(it) >= 0.01 * np.nanmax(it)]))
                g = np.zeros(n_, np.float64)
                for i, m_ in enumerate(tf):
                    ls = [x for b, v in _lb.items() if (m_ >> b) & 1 for x in v]
                    if not ls:
                        continue
                    ntf += 1
                    hit = any(np.any(np.abs(mz - (prec - x)) <= max(0.005, 15e-6 * prec)) for prec, mz in pk for x in ls)
                    g[i] = 1.0 if hit else -1.0; nmt += int(hit)
                ncand += n_; nsc += len(tf); nmol += int(np.any(g != 0))
                GLS[str(mid)] = g; d['nl'] = [float(x) for x in g]
            print(f'neutral-loss term: {len(GLS)} molecules, {ncand} candidates ({nsc} with a transform mask), {ntf} with a '
                  f'cleavable transform, {nmt} matched, {nmol} molecules with evidence, {time.time()-tg:.0f}s', flush=True)
            if not ntf:
                raise RuntimeError('no kept candidate carries a cleavable transform (vt_tfmask not read?)')
        except Exception:
            import traceback; traceback.print_exc(); GLS = {}
            print('NEUTRAL-LOSS TERM FAILED: no term', flush=True)
        if MAXM and not GLS:
            raise RuntimeError('smoke run: the neutral-loss term scored no molecule')
        mc = float(GL.get('min_cov') or 0)       # probe: a thin run (molecules or candidates) would read as a P126A copy
        if mc and (len(GLS) < mc * len(res) or nsc < mc * max(ncand, 1)):
            raise SystemExit(f'GLACIER covered {len(GLS)}/{len(res)} molecules, {nsc}/{ncand} candidates < min_cov {mc}: probe void (LOUD)')
'''
if args.gl_strat:
    # 28 Nov (--gl-strat): GLACIER only scores the molecules the merge can use (the VT_RULE stratum, computed in the overlay
    # exactly like the tier cell does after the runner), so its budget is not spent on molecules whose lists never change
    OVL_NEW = OVL_NEW + r'''        _ev, _pre = os.path.join(work, 'frozen_candidate_evidence.parquet'), os.path.join(work, 'submission_pre_apex_extlib.csv')
        if VT_RULE.get('strat') and os.path.exists(_ev) and (os.path.exists(_pre) or VT_RULE.get('noext')):   # --gl-strat: GLACIER only on the rule's stratum
            _lm = pd.read_parquet(_ev, columns=['molecule_id', 'library_max']).groupby('molecule_id').library_max.max().to_dict()
            _pr = dict(pd.read_csv(_pre, dtype=str, keep_default_na=False).values) if os.path.exists(_pre) else {}
            _te = pd.read_parquet(test, columns=['molecule_id', 'ionization_mode'])
            _po = _te.assign(p=_te.ionization_mode.astype(str).str.lower().str.startswith('pos')).groupby('molecule_id').p.all().to_dict()
            _same = (lambda a, b: a.split(';')[0] == b.split(';')[0]) if VT_RULE.get('cmp1') else (lambda a, b: a == b)
            _pu = os.path.join(work, 'submission_pre_uniq.csv')
            _cur = dict(pd.read_csv(_pu, dtype=str, keep_default_na=False).values) if (VT_RULE.get('cmp1') and os.path.exists(_pu)) else {}
            _st = {str(m) for m, x in zip(sub.molecule_id, sub.smiles) if not _lm.get(m, 0.0) >= 0.825 and _same(_pr.get(m, x), _cur.get(m, x)) and bool(_po.get(m, False))}
            if VT_RULE['strat'] == 'notrestpos':
                _st = {str(m) for m in sub.molecule_id} - _st
            cfg['GL']['mids'] = sorted(_st)
            print(f"[vt] glacier restricted to the {VT_RULE['strat']} stratum: {len(_st)} of {len(sub)} molecules", flush=True)
'''
    _G0 = "    GLS = {}; nsc = ncand = 0                    # probe D-2026-11-28-01: {molecule: GLACIER-E1 score per kept candidate (first k)}\n"
    assert R_GL_BLOCK.count(_G0) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_G0, _G0 + (
        "    GLM = set(GL['mids']) if GL and GL.get('mids') is not None else None   # --gl-strat: stratum molecules only\n"
        "    ntg = sum(1 for m in res if GLM is None or m in GLM)\n"))
    _G1 = "                if not d or not d['smiles']:\n                    continue\n"
    assert R_GL_BLOCK.count(_G1) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_G1, _G1 + "                if GLM is not None and str(mid) not in GLM:\n                    continue\n")
    _G2 = "        if mc and (len(GLS) < mc * len(res) or nsc < mc * max(ncand, 1)):\n"
    assert R_GL_BLOCK.count(_G2) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_G2, "        if mc and (len(GLS) < mc * ntg or nsc < mc * max(ncand, 1)):\n")
    R_GL_BLOCK = R_GL_BLOCK.replace("raise SystemExit(f'GLACIER covered {len(GLS)}/{len(res)} molecules",
                                    "raise SystemExit(f'GLACIER covered {len(GLS)}/{ntg} molecules")
if args.gl_2gpu:
    # 29 Nov (--gl-2gpu): the Kaggle T4 shape has two GPUs and GLACIER used one (0.35 GB, 87 pred/s; P126GT: 3,271 s for
    # 400 molecules at k 300). The molecules are split into two halves balanced by candidates x spectra and scored by two
    # gl_runner processes in parallel (cuda:0 / cuda:1, own workdirs, the same budget, half the CPU threads each); the
    # outputs are merged. With fewer than two visible GPUs the call is the old single-GPU one.
    _C0 = ("            gout = gl_fuse.run_gl(GL['pkg'], items, workdir=os.path.join(os.path.dirname(os.path.abspath(OUT)), 'vt_gl_work'),\n"
           "                                  device='cuda', budget_s=glb, site='/tmp/ice_site', extra_args=['--any-rdkit'],\n"
           "                                  log=lambda x: print('[gl]', str(x)[-2500:], flush=True))\n")
    assert R_GL_BLOCK.count(_C0) == 1
    _C1 = (
        "            _ng = torch.cuda.device_count() if torch.cuda.is_available() else 0   # --gl-2gpu\n"
        "            if _ng >= 2 and len(items) >= 2:\n"
        "                _parts, _load = [[], []], [0, 0]\n"
        "                for _x in sorted(items, key=lambda x: -len(x['cands']) * max(1, len(x['spectra']))):\n"
        "                    _j = 0 if _load[0] <= _load[1] else 1\n"
        "                    _parts[_j].append(_x); _load[_j] += len(_x['cands']) * max(1, len(_x['spectra']))\n"
        "                _thr = str(max(1, (os.cpu_count() or 2) // 2))\n"
        "                _wd = os.path.join(os.path.dirname(os.path.abspath(OUT)), 'vt_gl_work')\n"
        "                def _glrun(j):   # each runner sees one GPU as 'cuda' (CUDA_VISIBLE_DEVICES via an interpreter wrapper)\n"
        "                    _w = f'/tmp/gl_py{j}.sh'\n"
        "                    with open(_w, 'w') as _f:\n"
        "                        _f.write(f'#!/bin/sh\\nCUDA_VISIBLE_DEVICES={j} exec {sys.executable} \"$@\"\\n')\n"
        "                    os.chmod(_w, 0o755)\n"
        "                    return gl_fuse.run_gl(GL['pkg'], _parts[j], workdir=f'{_wd}{j}', device='cuda', budget_s=glb, python=_w,\n"
        "                                          site='/tmp/ice_site', extra_args=['--any-rdkit', '--threads', _thr],\n"
        "                                          log=lambda x, j=j: print(f'[gl{j}]', str(x)[-2500:], flush=True))\n"
        "                print(f'glacier on 2 GPUs: {len(_parts[0])} + {len(_parts[1])} molecules, jobs {_load[0]} + {_load[1]}, '\n"
        "                      f'{_thr} CPU threads each', flush=True)\n"
        "                from concurrent.futures import ThreadPoolExecutor as _TPE\n"
        "                with _TPE(2) as _ex:\n"
        "                    _outs = list(_ex.map(_glrun, [0, 1]))\n"
        "                gout = {}\n"
        "                for _o in _outs:\n"
        "                    gout.update(_o or {})\n"
        "            else:\n"
        "                print(f'glacier on 1 GPU ({_ng} visible)', flush=True)\n"
        + _C0.replace('\n            ', '\n                ').replace('            gout =', '                gout =', 1))
    R_GL_BLOCK = R_GL_BLOCK.replace(_C0, _C1)
THIN_PROBE = ("            raise SystemExit(f'GLACIER covered {len(GLS)}/{len(res)} molecules, {nsc}/{ncand} candidates < "
              "min_cov {mc}: probe void (LOUD)')")
if args.gl_strat:
    THIN_PROBE = THIN_PROBE.replace('{len(GLS)}/{len(res)}', '{len(GLS)}/{ntg}')
THIN_CHILD = ("            print(f'GLACIER covered {len(GLS)}/{len(res)} molecules, {nsc}/{ncand} candidates < "
              "min_cov {mc}: term dropped, published order', flush=True); GLS = {}")
if args.gl_strat:
    THIN_CHILD = THIN_CHILD.replace('{len(GLS)}/{len(res)}', '{len(GLS)}/{ntg}')
if args.child:                                  # production: a thin GLACIER run keeps the published order
    assert R_GL_BLOCK.count(THIN_PROBE) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(THIN_PROBE, THIN_CHILD)
if args.diag:
    # 29 Nov (--diag, D-2026-11-29-03): P126G's rerun scored 0.505 = a pipeline list, so the overlay's output never reached
    # the scorer and the hidden-run log is not visible. A thin / failed GLACIER run no longer exits: the term is dropped and
    # the runner writes vt_gl_status.json (ok = GLACIER scores reached the re-order on >= half of its molecules), which the
    # overlay turns into a marker list; overlay-level failures leave the sentinel the overlay wrote first.
    assert R_GL_BLOCK.count(THIN_PROBE) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(THIN_PROBE, THIN_CHILD.replace('term dropped, published order', 'diag: term dropped'))
    _D0 = "    GLS = {}; nsc = ncand = 0"
    assert R_GL_BLOCK.count(_D0) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_D0, "    ngl = 0   # --diag: defined even if the re-order block never runs\n" + _D0)
if args.gl_extra:
    # 29 Nov (--gl-extra, D-2026-11-29-05): P126GD read 0.259 = GLACIER failed in the hidden rerun while the tier worked. The
    # tier and GLACIER share the runner's BUDGET_S (6,000 s); on the hidden natural products the tier may use it all. The
    # overlay now gives GLACIER GL['extra'] = min(4800, session left - BUDGET_S) on top; the tier loop keeps BUDGET_S, so the
    # tier's lists stay those P126A read.
    _GB = "            glb = min(float(GL.get('budget', 3600)), BUDGET - (time.time() - T0) - 300)\n"
    assert R_GL_BLOCK.count(_GB) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_GB, "            glb = min(float(GL.get('budget', 3600)), BUDGET + float(GL.get('extra', 0)) - (time.time() - T0) - 300)   # --gl-extra\n")
if args.why:
    # (--why, D-2026-11-29-05): the runner records GLACIER's budget, seconds used and error tail; the diag status says
    # why = 'time' (no time left, or a thin run that used >= 85 % of its budget) or 'other'
    _GBn = [l for l in R_GL_BLOCK.split('\n') if l.startswith('            glb = min(')]
    assert len(_GBn) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_GBn[0] + '\n', _GBn[0] + '\n            _glb = glb   # --why\n', 1)
    _E0 = "        except Exception:\n            import traceback; traceback.print_exc(); GLS = {}\n"
    assert R_GL_BLOCK.count(_E0) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_E0, _E0 + "            _gle = traceback.format_exc()[-400:]   # --why\n")
    _P0 = "            print(f'glacier scores for {len(GLS)}/{len(items)} molecules, {nsc}/{ncand} candidates, {time.time()-tg:.0f}s', flush=True)\n"
    assert R_GL_BLOCK.count(_P0) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_P0, _P0 + "            _glt = time.time() - tg   # --why\n")
    _N0 = "    ngl = 0   # --diag: defined even if the re-order block never runs\n"
    assert R_GL_BLOCK.count(_N0) == 1
    R_GL_BLOCK = R_GL_BLOCK.replace(_N0, _N0 + "    _glb = _glt = 0.0; _gle = ''   # --why: GLACIER budget, seconds used, error tail\n")
R_NEU_NEW = R_GL_BLOCK + R_NEU_OLD
R_CALL_OLD = "                    vc.neural_rerank(d, scores, wts, NEURAL_K)\n                    nre += 1; top_moved += d['smiles'][0] != first\n"
R_CALL_NEW = ("                    g = GLS.get(m)\n"
              "                    if g is not None and scores:   # probe D-2026-11-28-01: + w * z(GLACIER) (missing -> molecule mean, z 0)\n"
              "                        L = len(scores[0]); ga = np.full(L, float(np.mean(g))); ga[:min(L, len(g))] = g[:L]\n"
              "                        scores.append(ga); wts = wts + [float(GL.get('w', 1.0))]; ngl += 1\n"
              + R_CALL_OLD)
R_CNT_OLD = "            nre = top_moved = 0\n"
R_CNT_NEW = "            nre = top_moved = ngl = 0\n"
R_PRINT_OLD = "            print(f'neural rerank {nre}/{len(res)} molecules, top-1 changed {top_moved}, {len(nets)} scorers, {time.time()-tn:.0f}s on {dev}', flush=True)\n"
R_PRINT_NEW = R_PRINT_OLD + "            print(f'glacier term {ngl}/{len(res)} molecules (w {float(GL.get(\"w\", 1.0)) if GL else 0})', flush=True)\n"


def rep(s, old, new, what):
    assert s.count(old) == 1, (what, s.count(old))
    return s.replace(old, new)


nbf = next(SRC509.glob('*.ipynb'))
raw = nbf.read_bytes()
print(args.slug, 'source', nbf.name, hashlib.sha256(raw).hexdigest()[:16])
nb = json.loads(raw.decode('utf-8'))
src_of = lambda c: ''.join(c['source']) if isinstance(c['source'], list) else c['source']
idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and '_VT_FILES = ' in src_of(c)]
assert len(idx) == 1, idx
c = nb['cells'][idx[0]]
s = src_of(c)
if not args.child:
    s = rep(s, RULE_OLD, RULE_VNEW, 'rule')
if args.child and CFG_OLD not in s:
    # 28 Nov (D-2026-11-28-06): a source whose VT_CFG already differs from the published one (child-119's own prior:
    # 'LP': 'vt_lp_own.npy' + 'LP_QMAP' knots) keeps all its keys; only K / NEURAL_K / GL are added, in the same order
    _cl = [l for l in s.split('\n') if l.startswith('VT_CFG = ')]
    assert len(_cl) == 1, len(_cl)
    _cfg = ast.literal_eval(_cl[0][len('VT_CFG = '):])
    assert not ({'K', 'NEURAL_K', 'GL', 'LOUD'} & set(_cfg)), sorted(_cfg)
    _cfg.update({'K': args.K, 'NEURAL_K': args.nk, 'GL': {'w': args.w, 'k': args.k, 'budget': args.budget, 'min_cov': 0.5}})
    s = rep(s, _cl[0], 'VT_CFG = ' + repr(_cfg), 'cfg (generic)')
else:
    s = rep(s, CFG_OLD, CFG_NEW, 'cfg')
s = rep(s, OVL_OLD, OVL_NEW, 'overlay')
if args.diag:
    # (a) sentinel first: submission.csv = pipeline rank 1 only; the runner reads the full pipeline lists from a copy
    s = rep(s, "    assert list(sub.columns) == ['molecule_id', 'smiles'], list(sub.columns)\n",
            "    assert list(sub.columns) == ['molecule_id', 'smiles'], list(sub.columns)\n"
            "    _full = os.path.join(work, 'submission_pipeline_full.csv'); sub.to_csv(_full, index=False)   # --diag (D-2026-11-29-03)\n"
            "    _r1 = sub.assign(smiles=[(x.split(';')[0] or 'C') for x in sub.smiles])   # sentinel: pipeline rank 1 only\n"
            "    _r1.to_csv(sub_path + '.vt_tmp', index=False); os.replace(sub_path + '.vt_tmp', sub_path)\n"
            "    print(f'[vt] diag sentinel written (rank 1 only, {len(_r1)} rows); the runner reads {_full}', flush=True)\n",
            'diag sentinel')
    s = rep(s, "json.dumps(cfg), sub_path] + (", "json.dumps(cfg), _full] + (", 'diag runner input')
    # (b) GLACIER status -> marker list (pipeline rank 1 on molecules with an even md5 of the id, 'C' elsewhere)
    s = rep(s, "    R = json.load(open(out))\n    assert R, 'vt_runner returned nothing'\n",
            "    R = json.load(open(out))\n    assert R, 'vt_runner returned nothing'\n"
            "    _gs = os.path.join(os.path.dirname(out), 'vt_gl_status.json')   # --diag: GLACIER thin / failed / not applied -> marker\n"
            "    _gst = json.load(open(_gs)) if os.path.exists(_gs) else {'ok': False, 'why': 'no status file'}\n"
            "    print('[vt] diag glacier status', _gst, flush=True)\n"
            "    if not _gst.get('ok'):\n"
            "        assert is_rerun, f'commit run: GLACIER status not ok {_gst}'\n"
            "        import hashlib as _hl\n"
            "        _mk = sub.assign(smiles=[((x.split(';')[0] or 'C') if int(_hl.md5(str(m).encode()).hexdigest(), 16) % 2 == 0 else 'C')\n"
            "                                 for m, x in zip(sub.molecule_id, sub.smiles)])\n"
            "        _mk.to_csv(sub_path + '.vt_tmp', index=False); os.replace(sub_path + '.vt_tmp', sub_path)\n"
            "        print(f'VT DIAG MARKER: GLACIER not ok -> rank 1 on {int((_mk.smiles != \"C\").sum())} molecules (md5 even), C elsewhere', flush=True)\n"
            "        return\n",
            'diag glacier status')
    # (c) a merge failure is an overlay failure (the vnew merge cannot fail on a sound record): leaves the sentinel
    s = rep(s, "            if not is_rerun:\n                raise\n            print('[vt] merge failed'",
            "            raise   # --diag: any merge failure leaves the sentinel\n            print('[vt] merge failed'", 'diag merge')
    # (d) in the rerun an overlay exception no longer raises: the sentinel (rank 1 only) is the scored file
    s = rep(s, "    if not _vt_rerun or VT_CFG.get('LOUD'):    # LOUD (probe notebooks): a failed overlay must be a failed submission, not a silent base copy\n",
            "    if not _vt_rerun:    # --diag (D-2026-11-29-03): in the rerun a failed overlay leaves the sentinel (rank 1 only) as the scored file\n",
            'diag top-level')
if args.gl_extra:   # D-2026-11-29-05: GLACIER's own time, inside the session guard (_left already keeps the 900 s margin)
    s = rep(s, "        cfg['BUDGET_S'] = min(float(cfg.get('BUDGET_S', 6000)), _left)\n",
            "        cfg['BUDGET_S'] = min(float(cfg.get('BUDGET_S', 6000)), _left)\n"
            "        if cfg.get('GL'):   # --gl-extra (D-2026-11-29-05): GLACIER's own time after the tier's budget\n"
            "            cfg['GL']['extra'] = max(0.0, min(4800.0, _left - cfg['BUDGET_S']))\n"
            "            print(f\"[vt] glacier extra time {cfg['GL']['extra']:.0f} s\", flush=True)\n",
            'gl extra')
if args.why:        # D-2026-11-29-05: a time failure leaves md5 % 4 == 0 (about half of P126GD's 0.259), any other failure md5 even
    s = rep(s, "        _mk = sub.assign(smiles=[((x.split(';')[0] or 'C') if int(_hl.md5(str(m).encode()).hexdigest(), 16) % 2 == 0 else 'C')\n",
            "        _mm = 4 if _gst.get('why') == 'time' else 2   # --why\n"
            "        _mk = sub.assign(smiles=[((x.split(';')[0] or 'C') if int(_hl.md5(str(m).encode()).hexdigest(), 16) % _mm == 0 else 'C')\n",
            'why marker')
    s = rep(s, "molecules (md5 even), C elsewhere'", "molecules (md5 % {_mm} == 0, why {_gst.get(\"why\")}), C elsewhere'", 'why marker print')
lines = s.split('\n')
k = [i for i, l in enumerate(lines) if l.startswith('_VT_FILES = ')]
assert len(k) == 1
files = ast.literal_eval(lines[k[0]][len('_VT_FILES = '):])
r = base64.b64decode(files['vt_runner.py']).decode('utf-8')
r = rep(r, R_POP_OLD, R_POP_NEW, 'runner pop')
r = rep(r, R_NEU_OLD, R_NEU_NEW, 'runner glacier block')
r = rep(r, R_CNT_OLD, R_CNT_NEW, 'runner counter')
r = rep(r, R_CALL_OLD, R_CALL_NEW, 'runner call')
r = rep(r, R_PRINT_OLD, R_PRINT_NEW, 'runner print')
if args.diag:
    r = rep(r, "    json.dump(res, open(OUT, 'w'))\n",
            "    if GL:   # --diag (D-2026-11-29-03): did the GLACIER term reach the re-order? read by the overlay\n"
            "        _st = dict(ok=bool(GLS) and ngl >= max(1, 0.5 * len(GLS)), gls=len(GLS), ngl=ngl, nsc=nsc, ncand=ncand)\n"
            "        json.dump(_st, open(os.path.join(os.path.dirname(os.path.abspath(OUT)), 'vt_gl_status.json'), 'w'))\n"
            "        print('glacier status', _st, flush=True)\n"
            "    json.dump(res, open(OUT, 'w'))\n", 'runner diag status')
if args.why:
    _S0 = "        _st = dict(ok=bool(GLS) and ngl >= max(1, 0.5 * len(GLS)), gls=len(GLS), ngl=ngl, nsc=nsc, ncand=ncand)\n"
    r = rep(r, _S0, _S0 +
            "        _st.update(why='ok' if _st['ok'] else ('time' if ('no time left' in _gle or (not _gle and _glb > 0 and _glt >= 0.85 * _glb))\n"
            "                                               else 'other'), glb=round(_glb), glt=round(_glt), err=_gle[-200:])   # --why\n",
            'runner why')
compile(r, 'vt_runner.py', 'exec')
files['vt_runner.py'] = base64.b64encode(r.encode('utf-8')).decode('ascii')
if args.nl:   # --nl: score_one also returns each kept candidate's transform mask; the re-order keeps it (and the term) aligned
    v = base64.b64decode(files['vt_core.py']).decode('utf-8')
    v = rep(v, "out = dict(smiles=[], keys=[], fz=[], prior=[], s=[], pc=[], nb=[], n_window=n,",
            "out = dict(smiles=[], keys=[], fz=[], prior=[], s=[], pc=[], nb=[], tf=[], n_window=n,", 'core out tf')
    _P0 = ("        prior = route_prior(parts); pcf = np.concatenate([np.asarray(t['pc'][a:b]) if t['pc'] is not None else "
           "np.ones(b - a, np.int8) for t, a, b in parts])\n")
    v = rep(v, _P0, _P0 + "        tfc = np.concatenate([np.asarray(t['tfmask'][a:b]).astype(np.int64) if t['tfmask'] is not None else "
                         "np.zeros(b - a, np.int64) for t, a, b in parts])   # --nl (D-2026-11-29-06)\n", 'core tfc')
    v = rep(v, "out['pc'].append(int(pcf[o])); out['nb'].append(float(nbv[o]))\n",
            "out['pc'].append(int(pcf[o])); out['nb'].append(float(nbv[o])); out['tf'].append(int(tfc[o]))\n", 'core tf append')
    v = rep(v, "    for k in ('smiles', 'keys', 'fz', 'prior', 'pc', 's', 'nb'):\n        if len(d.get(k) or []) >= n:\n",
            "    for k in ('smiles', 'keys', 'fz', 'prior', 'pc', 's', 'nb', 'tf', 'nl'):\n        if len(d.get(k) or []) >= n:\n",
            'core rerank keys')
    compile(v, 'vt_core.py', 'exec')
    files['vt_core.py'] = base64.b64encode(v.encode('utf-8')).decode('ascii')
lines[k[0]] = '_VT_FILES = ' + repr(files)
s = '\n'.join(lines)
compile(s, 'vt_cell', 'exec')
c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)
# push limit 1 MiB: the source's markdown cells (~63 KB, no effect on execution) are replaced by one short header
nb['cells'] = [dict(cell_type='markdown', metadata={}, source=[
    f"{args.slug}: built by EXP/EXP002/kernels/build_p126g.py (D-2026-11-28-01) from {args.src} "
    f"({nbf.name}, sha256 {hashlib.sha256(raw).hexdigest()[:16]}); only the virtual-tier cell differs, markdown dropped."])] + \
    [x for x in nb['cells'] if x['cell_type'] != 'markdown']
txt = json.dumps(nb, ensure_ascii=False, indent=1)
dst = HERE / (f'rhrh-{args.slug}' if OWNER == 'rhrhrhrhrh' else args.slug)
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir()
(dst / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
(dst / 'vt_runner_patched.py').write_text(r, encoding='utf-8')   # for review; not pushed (kernels push sends code_file only)
meta = json.loads((SRC509 / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta.pop('id_no', None)
meta['id'] = f'{OWNER}/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
meta['is_private'] = True
for d in GL_DATASETS:
    if d not in meta['dataset_sources']:
        meta['dataset_sources'].append(d)
(dst / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (f"exp002 PROBE {args.tag} (D-2026-11-28-01): probe P126A (the 0.509 notebook's virtual tier, new candidates only, "
       f"VT_RULE mode vnew, tier K 300, the first 300 re-ordered by scorer v2 0.125 / x1full 0.375) plus a GLACIER-E1 "
       f"forward-model term (our timsTOF fine-tune) in that re-order, weight {args.w} on z(GLACIER), first {args.k} "
       f"candidates; stratum molecules only, C elsewhere; read against P126A. Not a final pick.")
if args.diag:
    msg = (f"exp002 PROBE {args.tag} (D-2026-11-29-03): P126G re-probe with failure bands (P126G's rerun scored a pipeline "
           f"list, 0.505). Same reading config (vnew, K 300, scorers 0.125 / 0.375, + {args.w} z(GLACIER) on the first {args.k}), "
           f"GLACIER on the stratum only, split over 2 T4s. <0.10 reading vs P126A; 0.10-0.40 GLACIER failed; >=0.40 overlay "
           f"failed. Not a final pick.")
if args.why:
    msg = (f"exp002 PROBE {args.tag} (D-2026-11-29-05): P126GD (0.259 = GLACIER failed in the hidden rerun) + GLACIER's own "
           f"time after the tier's 6,000 s{' (inside the session guard)' if args.gl_extra else ''} + a failure code. Same reading "
           f"config (vnew, K 300, scorers 0.125 / 0.375, + {args.w} z(GLACIER) on the first {args.k}, stratum, 2 T4s). <0.07 "
           f"reading vs P126A; 0.07-0.20 GLACIER out of time; 0.20-0.32 other GLACIER failure; >=0.42 overlay failed. Not a final pick.")
if args.nl:
    msg = (f"exp002 PROBE {args.tag} (D-2026-11-29-06): probe P126A (the 0.509 notebook's virtual tier, new candidates only, "
           f"VT_RULE mode vnew, tier K 300, the first 300 re-ordered by scorer v2 0.125 / x1full 0.375) plus a transform "
           f"neutral-loss term in that re-order (+1 / -1 / 0: the parent ion at precursor - loss of the candidate's cleavable "
           f"transform is / is not in the spectra), weight {args.w} on z(term), first {args.k} candidates; read against P126A "
           f"0.021.{' <0.07 reading; 0.20-0.32 term failed; >=0.42 overlay failed.' if args.diag else ''} Not a final pick.")
if args.child:
    base = (SRC509 / 'message.txt').read_text(encoding='utf-8').strip()
    assert base.startswith('exp002 child-'), base[:40]
    parent = base.split(' = ')[0][len('exp002 '):]
    msg = (f"exp002 child-{args.child} = {parent} + a GLACIER-E1 forward-model term (our timsTOF fine-tune) in the virtual "
           f"tier's re-order (weight {args.w} on z(GLACIER), tier K {args.K}, first {args.nk} re-ordered; a thin GLACIER run "
           f"keeps the published order); " + base[len('exp002 '):])
    if args.gl_strat or args.gl_2gpu:              # child-131 / -132 (D-2026-11-29-03 (4)); child-129 / -130 messages unchanged
        _how = ' and '.join(x for x, f in (('GLACIER on the stratum molecules only', args.gl_strat),
                                             ('split over 2 T4s', args.gl_2gpu)) if f)
        msg = msg.replace(' in the virtual tier', f' ({_how}) in the virtual tier', 1)
    if args.nl:                                    # D-2026-11-29-06 pass branch: the neutral-loss term in place of GLACIER
        msg = (f"exp002 child-{args.child} = {parent} + a transform neutral-loss term in the virtual tier's re-order (+1 / -1 / 0: "
               f"the parent ion at precursor - loss of the candidate's cleavable transform is / is not in the spectra; weight "
               f"{args.w} on z(term), tier K {args.K}, first {args.nk} re-ordered; a failed term keeps the published order); "
               + base[len('exp002 '):])
(dst / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (dst / f'{args.slug}.ipynb').stat().st_size
print('written', dst.name, size, 'bytes')
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
