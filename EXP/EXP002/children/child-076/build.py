"""child-076 (prepared 25 Oct, NOT queued; parameters wait for the 26-28 Oct readings): child-064b r3 + lab v12's class-3 generator
for gated molecules.

child-064b r3 inserts, for molecules the class-3 gate flags (RAW_TOP1 < 1.5 AND library match < 0.8), the best SWAP product
(engine 1's spectral parents, r2b order) at rank 3. child-076 replaces that insert's candidate source with lab v12's generator:
parents = engine 1's spectral analogs (EngineCfg defaults, top 6, sim >= 0.3) u six MS2DeepScore parents (plain-torch export,
alignment asserted); every parent expanded on its own (derive 60 / parent, SWAP per parent, top 100 SWAP products by r2b);
ranked by RANK ('R2' = z(r2b) + 2 log1p(n_par) + 2 fr_int, lab v12's pre-registered ranker; 'r2b' = r2b f.z only). Everything
else is child-064b r3 byte-for-byte. The generation runs after the base lists, for gated molecules only, in forked workers
(4 at a time, 600 s alarm each; analogs computed in the parent because engine 1's parallel numba search has already run there).
A molecule without a child-076 list keeps child-064b's SWAP insert.
    .venv/Scripts/python.exe EXP/EXP002/children/child-076/build.py [R2|r2b] [insert_rank] [owner]
Output: EXP/EXP002/kernels/c076_c064b_<rank>_r<insert_rank>/ (owner rafiurrahman01, or shahedtheboss for a k4 dry run).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RANK = sys.argv[1] if len(sys.argv) > 1 else 'R2'
C3_RANK = int(sys.argv[2]) if len(sys.argv) > 2 else 3
OWNER = sys.argv[3] if len(sys.argv) > 3 else 'rafiurrahman01'
TEST = len(sys.argv) > 4 and sys.argv[4] == 'test'   # code-path test: the generator runs for EVERY molecule (the dummy test has none gated)
assert RANK in ('R2', 'r2b') and 1 <= C3_RANK <= 5 and OWNER in ('rafiurrahman01', 'shahedtheboss')
SRC_DIR = ROOT / 'EXP/EXP002/kernels/c064b_r3'
v12 = (ROOT / 'EXP/EXP002/children/probes/build_lean_v12.py').read_text(encoding='utf-8')
all_src = (ROOT / 'EXP/EXP002/children/probes/build_lean_all.py').read_text(encoding='utf-8')
MS2_SETUP = all_src[all_src.index("import torch\nfrom casmi.spectra import clean_peaks as _mcl"):all_src.index("_MRUN0, _MGEN0 = E.run, E.generate")]
HELPERS = v12[v12.index("from casmi import derive as _vdv, frag as _vfr"):v12.index("V_RANK = '__RANK__'")]
loop = v12[v12.index("def _v_alarm(signum, frame):"):v12.index("_vstat['tasks'] = len(_vtasks)")]
assert 'def _v_task(task):' in loop and 'def _v_swap_raw_one' in HELPERS and 'def _ms2_parent_sids' in MS2_SETUP
# analogs move to the parent: the task carries the spectral parents
old_an = ("        analogs = E.analogs(sq, target)\n"
          "        spec = [int(a[0]) for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]\n")
assert loop.count(old_an) == 1
loop = loop.replace("    mid, target, sq, z, ms2 = task\n", "    mid, target, sq, z, ms2, spec = task\n").replace(old_an, "")
# _VN belongs to the standalone probe and is not defined in this notebook.
# Keep diagnostics local to this child; otherwise a NameError abandons results
# inside the copied pool-retry handler after the first completed future.
assert loop.count('if _VN or ') == 1
loop = loop.replace('if _VN or ', 'if C76_ALL or ')
CELL = ("# ---- child-076: lab v12's class-3 generator for GATED molecules (prepared 25 Oct; see build.py). r2b = child-064's _SWB.\n"
        "_RB = _SWB\n" + f"C76_ALL = {TEST}\n" + MS2_SETUP + HELPERS + f"V_RANK = '{RANK}'\n" + r'''import concurrent.futures as _vcf, multiprocessing as _vmp, signal as _vsig, resource as _vres
_c76t0 = time.time()
_vstat = dict(gated=0, tasks=0, with_cands=0, cands=0, parents_spec=0, parents_ms2=0, logits_failed=0, crashed=0, timeouts=0)
_vtasks = []
for _vm, _vsub in te.groupby('molecule_id', sort=False):
    _raw = RAW_TOP1.get(str(_vm)); _bv = BASE.get(_vm) or BASE.get(str(_vm))
    _lm = float(_bv[2]) if (_bv is not None and len(_bv) > 2) else None
    if not C76_ALL and (_raw is None or _lm is None or not (_raw < 1.5 and _lm < 0.8)):
        continue
    _vstat['gated'] += 1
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
    analogs = E.analogs(sq, target)
    spec = [int(a[0]) for a in analogs if a[1] >= E.cfg.gen_min_sim][:E.cfg.gen_n_analog]
    _vtasks.append((str(_vm), target, sq, z, ms2, spec))
print('C76 tasks prepared', len(_vtasks), json.dumps(_vstat), f'{time.time() - _c76t0:.0f}s', flush=True)
''' + loop + r'''_vstat['tasks'] = len(_vtasks)
C76_BY_MID = _vrows
print('C76_GEN_APPLIED', json.dumps(_vstat), f'{time.time() - _c76t0:.0f}s', flush=True)
''')
src = lambda c: ''.join(c['source'])
mk = lambda s: dict(cell_type='code', metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))
nb = json.loads(next(SRC_DIR.glob('*.ipynb')).read_text(encoding='utf-8'))
cells = nb['cells']
bl = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and src(c).startswith("'''all molecules -> base lists")]
ins = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and src(c).startswith('# ---- child-063 (D-2026-10-22-03, = child-059')]
assert len(bl) == 1 and len(ins) == 1 and bl[0] < ins[0]
s = src(cells[ins[0]])
old_gate = '        if _raw is not None and _lm is not None and _raw < C3_TOP_TH and _lm < C3_LIB_TH:\n'
assert s.count(old_gate) == 1
s = s.replace(old_gate, '        if C76_ALL or (_raw is not None and _lm is not None and _raw < C3_TOP_TH and _lm < C3_LIB_TH):\n')
# The code-path smoke must exercise insertion as well as generation. Production
# keeps C76_ALL=False and therefore retains the original eligibility predicate.
s = s.replace('_c3rows, _c3g, _c3i = [], 0, 0', '_c3rows, _c3g, _c3i, _c76i = [], 0, 0, 0')
s = s.replace("                _c3i += 1\n", "                _c3i += 1\n                _c76i += int(bool(C76_BY_MID.get(str(_cm))))\n")
s = s.replace('dict(gated=_c3g, inserted=_c3i, molecules=', 'dict(gated=_c3g, inserted=_c3i, from_c76=_c76i, molecules=')
old_src = ("            if USE_SWAP and str(_cm) in _c3tg:\n"
           "                _kk = _c3tg[str(_cm)]\n"
           "                _cc += list(zip(SW_BY_TARGET.get(_kk, []), SW_FZ_BY_TARGET.get(_kk, [])))\n")
assert s.count(old_src) == 1
s = s.replace(old_src, "            if C76_BY_MID.get(str(_cm)):                 # child-076: lab v12 generator list (already ranked)\n"
                       "                _cc += [(_x, -float(_j)) for _j, _x in enumerate(C76_BY_MID[str(_cm)])]\n"
                       "            elif USE_SWAP and str(_cm) in _c3tg:\n"
                       "                _kk = _c3tg[str(_cm)]\n"
                       "                _cc += list(zip(SW_BY_TARGET.get(_kk, []), SW_FZ_BY_TARGET.get(_kk, [])))\n")
s = s.replace("C3_RANK, C3_TOP_TH, C3_LIB_TH = 3, 1.5, 0.8", f"C3_RANK, C3_TOP_TH, C3_LIB_TH = {C3_RANK}, 1.5, 0.8")
assert f"C3_RANK, C3_TOP_TH, C3_LIB_TH = {C3_RANK}, 1.5, 0.8" in s
cells[ins[0]]['source'] = s.splitlines(keepends=True)
cells.insert(bl[0] + 1, mk(CELL))
for c in cells:
    if c['cell_type'] == 'code':
        compile('\n'.join(l for l in src(c).splitlines() if not l.lstrip().startswith(('!', '%'))), 'c', 'exec')
meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
slug = f'enveda-exp002-{"t-" if TEST else ""}c076-c064b-{RANK.lower()}-r{C3_RANK}' + ('-k4' if OWNER == 'shahedtheboss' else '')
meta.update(id=f'{OWNER}/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
meta['kernel_sources'] = list(dict.fromkeys(list(meta.get('kernel_sources') or []) + ['rafiurrahman01/enveda-exp002-ms2ds-export']))
out = ROOT / (f'EXP/EXP002/kernels/{"t_" if TEST else ""}c076_c064b_{RANK.lower()}_r{C3_RANK}' + ('_k4' if OWNER == 'shahedtheboss' else ''))
out.mkdir(parents=True, exist_ok=True)
(out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
(out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
print('built', out.relative_to(ROOT), meta['id'], '| cells', len(cells), '| kernel_sources', meta['kernel_sources'])
