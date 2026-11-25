"""child-118 = child-117 + a MetFrag-lite term in the virtual tier's re-order (D-2026-11-25-06).

The tier's runner already re-orders its first NEURAL_K (40) candidates by s + sum_m w_m z(score_m) (two spectrum scorers,
vt_core.neural_rerank; every candidate keeps its own s for the merge margins). child-118 appends one more score to that
list: the untrained MetFrag-lite score (child-106 / g2m frag_rescore.py, sha256 eeacdcf0...) with weight 0.5, the weight
fixed by expA227 (PASS, D-2026-11-22-15) and used by g2m (real-test transfer: the MetFrag order moved one public truth to
generated rank 1, D-2026-11-23-01). Nothing else changes; the merge rule, margins and fill are untouched, so only the order
inside the tier's block (which tier structures fill ranks 3-10, which one is tried first against the margins) moves.

Safety: MetFrag time is capped (MF_BUDGET_S 900 s and the runner's own BUDGET); a molecule whose MetFrag fails keeps the
child-117 order; in the commit smoke (12 molecules) any MetFrag failure or a term that never applies raises.
usage: python build_c118_vtmf.py [--slug enveda-exp002-c118-vtmf]
"""
import argparse
import ast
import base64
import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'enveda-exp002-c117-ownlp'
FRAG_SHA = 'eeacdcf0afb173a8b438054d93c30f061df7c9c69d1ae32db3530b2916f2e6a7'

ap = argparse.ArgumentParser()
ap.add_argument('--slug', default='enveda-exp002-c118-vtmf')
ap.add_argument('--w', type=float, default=0.5)
args = ap.parse_args()

raw = (SRC / f'{SRC.name}.ipynb').read_bytes()
print('child-117 notebook sha256', hashlib.sha256(raw).hexdigest())
nb = json.loads(raw.decode('utf-8'))


def cell_src(c):
    return ''.join(c['source']) if isinstance(c['source'], list) else c['source']


def set_src(c, s):
    c['source'] = s if isinstance(c['source'], str) else s.splitlines(keepends=True)


def rep(s, old, new, what):
    assert s.count(old) == 1, (what, s.count(old))
    return s.replace(old, new)


# ---- runner patch
R_CFG_OLD = "    NEURAL = CFG.pop('NEURAL', None) or []; NEURAL_K = int(CFG.pop('NEURAL_K', 40))\n"
R_CFG_NEW = R_CFG_OLD + ("    MF = CFG.pop('MF', None) or {}; SPEC = {}       # child-118: MetFrag-lite term in the re-order "
                         "(dict w, budget_s; frag_rescore.py next to this file)\n")
R_SPEC_OLD = "        spectra = spectra[:16]\n"
R_SPEC_NEW = R_SPEC_OLD + "        if MF:\n            SPEC[str(mid)] = spectra\n"
R_INIT_OLD = "            nre = top_moved = 0\n"
R_INIT_NEW = R_INIT_OLD + (
    "            _fr = None; _mf_cache = {}; _mf_n = _mf_err = _mf_top = 0; _mf_s = 0.0; _mf_end = 0.0\n"
    "            if MF:\n"
    "                import frag_rescore as _fr\n"
    "                try:\n"
    "                    _fr.warmup()\n"
    "                except Exception:\n"
    "                    pass\n"
    "                _mf_end = time.time() + min(float(MF.get('budget_s', 900)), max(0.0, BUDGET - (time.time() - T0)))\n")
R_CALL_OLD = "                    vc.neural_rerank(d, scores, wts, NEURAL_K)\n"
R_CALL_NEW = (
    "                    if MF and SPEC.get(m) and time.time() < _mf_end:   # child-118: MetFrag-lite as one more re-order score\n"
    "                        _n = min(NEURAL_K, len(d['smiles']))\n"
    "                        try:\n"
    "                            _t = time.time()\n"
    "                            _ms = _fr.score_molecule(SPEC[m], d['smiles'][:_n], cache=_mf_cache)\n"
    "                            _ms = np.array([np.nan if v is None else float(v) for v in _ms], np.float64)\n"
    "                            _mf_s += time.time() - _t\n"
    "                            if len(_ms) == _n and np.isfinite(_ms).sum() >= 2:\n"
    "                                scores.append(_ms); wts = wts + [float(MF['w'])]; _mf_n += 1\n"
    "                        except Exception as _e:\n"
    "                            _mf_err += 1; print('MetFrag error', m, repr(_e)[:200], flush=True)\n"
    "                            if MAXM:\n"
    "                                raise\n"
    "                    _first0 = d['smiles'][0]\n"
    + R_CALL_OLD)
R_PRINT_OLD = "            print(f'neural rerank {nre}/{len(res)} molecules, top-1 changed {top_moved}, {len(nets)} scorers, {time.time()-tn:.0f}s on {dev}', flush=True)\n"
R_PRINT_NEW = (
    "            print(f'neural rerank {nre}/{len(res)} molecules, top-1 changed {top_moved}, {len(nets)} scorers, {time.time()-tn:.0f}s on {dev}', flush=True)\n"
    "            if MF:\n"
    "                print(f'MetFrag term (w {MF[\"w\"]}): applied {_mf_n} molecules, errors {_mf_err}, {_mf_s:.0f}s', flush=True)\n"
    "                assert not MAXM or _mf_n >= 1, 'smoke run: the MetFrag term never applied'\n")

# ---- VT cell patch
C_CFG_OLD = "'LP_AFFINE': [2.00577755567526, 7.233194821769319]}"
C_CFG_NEW = f"'LP_AFFINE': [2.00577755567526, 7.233194821769319], 'MF_W': {args.w!r}, 'MF_BUDGET_S': 900}}"
C_MF_OLD = "    cfg = dict(VT_CFG); cfg.pop('LOUD', None)\n"
C_MF_NEW = C_MF_OLD + (
    "    if cfg.get('MF_W'):                        # child-118: MetFrag-lite term in the tier's re-order (expA227 weight)\n"
    "        _fsrc = globals().get('_physical')    # frag_rescore.py source, pinned in the notebook's fragment cell\n"
    "        _fok = isinstance(_fsrc, str) and __import__('hashlib').sha256(_fsrc.encode()).hexdigest() == "
    f"'{FRAG_SHA}'\n"
    "        _mfw, _mfb = float(cfg.pop('MF_W')), float(cfg.pop('MF_BUDGET_S', 900))\n"
    "        if _fok:\n"
    "            open(os.path.join(vdir, 'frag_rescore.py'), 'w', encoding='utf-8').write(_fsrc)\n"
    "            cfg['MF'] = dict(w=_mfw, budget_s=_mfb); print('[vt] MetFrag term', cfg['MF'], flush=True)\n"
    "        else:\n"
    "            assert is_rerun, 'frag_rescore source missing or changed'\n"
    "            print('[vt] MetFrag source missing: term off (child-117 order)', flush=True)\n")

hits = 0
for c in nb['cells']:
    if c['cell_type'] != 'code':
        continue
    s0 = cell_src(c)
    if '_VT_FILES = ' not in s0:
        continue
    hits += 1
    lines = s0.split('\n')
    k = next(i for i, l in enumerate(lines) if l.startswith('_VT_FILES = '))
    files = ast.literal_eval(lines[k][len('_VT_FILES = '):])
    run = base64.b64decode(files['vt_runner.py']).decode('utf-8')
    run = rep(run, R_CFG_OLD, R_CFG_NEW, 'runner cfg')
    run = rep(run, R_SPEC_OLD, R_SPEC_NEW, 'runner spectra')
    run = rep(run, R_INIT_OLD, R_INIT_NEW, 'runner init')
    run = rep(run, R_CALL_OLD, R_CALL_NEW, 'runner call')
    run = rep(run, R_PRINT_OLD, R_PRINT_NEW, 'runner print')
    compile(run, 'vt_runner.py', 'exec')
    (HERE / 'tmp_vt_runner_c118.py').write_text(run, encoding='utf-8')   # for the local test; not part of the kernel
    files['vt_runner.py'] = base64.b64encode(run.encode('utf-8')).decode('ascii')
    lines[k] = '_VT_FILES = ' + repr(files)
    s = '\n'.join(lines)
    s = rep(s, C_CFG_OLD, C_CFG_NEW, 'cell cfg')
    s = rep(s, C_MF_OLD, C_MF_NEW, 'cell mf')
    compile(s, 'vt_cell', 'exec')
    set_src(c, s)
assert hits == 1, hits
frag_cells = [c for c in nb['cells'] if c['cell_type'] == 'code' and cell_src(c).startswith('from pathlib import Path\n_physical = ')]
assert len(frag_cells) == 1 and FRAG_SHA in cell_src(frag_cells[0]), 'fragment cell with the pinned source not found'
assert nb['cells'].index(frag_cells[0]) < next(i for i, c in enumerate(nb['cells']) if '_VT_FILES = ' in cell_src(c))
txt = json.dumps(nb, ensure_ascii=False, indent=1)

DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'rafiurrahman01/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
msg = msg.replace('exp002 child-117 = ', f'exp002 child-118 = child-117 + MetFrag-lite term (w {args.w}) in the virtual tier re-order; child-117 = ', 1)
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes')
assert size < 1_048_576, 'notebook over the 1 MiB push limit'
