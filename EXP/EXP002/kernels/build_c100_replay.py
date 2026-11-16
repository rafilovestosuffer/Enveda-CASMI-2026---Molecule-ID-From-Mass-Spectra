"""expA215 (16 Nov 2026): whole-pipeline replay of child-100 (public 0.492, our best) on the expA214 replay set.

Same replay set, replay cell and pinned-pipeline patches as build_c099_replay.py (expA214; its v1 died after 2.6 h on
the frozen pipeline's 'Engine 2 did not cover all active molecules' assert, which v2 of patch_frozen logs instead).
Changes against EXP/EXP002/kernels/c100_net_lam035 (nothing else):
  1. replay cell before the session cell; session cell reads replay_comp first (full scoring path);
  2. pinned pipeline: patch_frozen() from build_c099_replay.py (paths + the engine-2 assert);
  3. N-1c cell: reads the replay test.parquet (inp='/kaggle/working/replay_comp') instead of the hidden-test glob;
  4. ExtLib overlay call: reads replay_in (each query's own references removed) instead of /kaggle/input;
  5. last cells: the N-1c LAM ladder (0, 0.25, 0.35, 0.40, 0.50) rebuilt from submission_pre_n1c.csv, each followed by
     the same ExtLib overlay -> submission_lam*.csv; then expA214's scorer (MRR@25 on the metric identity of every
     answer file, per-molecule ranks).
Limits as expA214: MassBank QTOF/QFT spectra, 226 molecules, the network sees only replay neighbours (the hidden test
has more molecules, so edge density differs). Paired layer comparisons only, never a public-score estimate.
usage: python EXP/EXP002/kernels/build_c100_replay.py [--owner kmiftuh]
"""
import json
import sys
from pathlib import Path

import build_c099_replay as B

HERE = Path(__file__).resolve().parent
SRC = HERE / 'c100_net_lam035'
DST = HERE / 'c100_replay'
NB = 'enveda-exp002-c100-net-lam035.ipynb'
OUT_NB = 'enveda-exp215-c100-replay.ipynb'
OWNER = sys.argv[sys.argv.index('--owner') + 1] if '--owner' in sys.argv else 'kmiftuh'

LADDER_CELL = r'''# -- expA215: N-1c LAM ladder on the replay, each followed by the same ExtLib overlay --
import shutil, os
from pathlib import Path
W = Path('/kaggle/working')
if (W / 'submission_pre_n1c.csv').exists():
    shutil.copy(W / 'submission.csv', W / 'submission_final_c100.csv')
    for _lam in (0.0, 0.25, 0.35, 0.40, 0.50):
        try:
            _d = W / ('lam%03d' % int(round(_lam * 100))); _d.mkdir(exist_ok=True)
            shutil.copy(W / 'submission_pre_n1c.csv', _d / 'submission.csv')
            for _n in ('frozen_candidate_evidence.parquet',):
                if (W / _n).exists(): shutil.copy(W / _n, _d / _n)
            if _lam > 0:
                _n1c(work=str(_d), inp='/kaggle/working/replay_comp', LAM=_lam, TAU=0.6)
            shutil.copy(_d / 'submission.csv', W / ('submission_lam%03d_net.csv' % int(round(_lam * 100))))
            _apex_extlib_overlay(work=str(_d), inp='/kaggle/working/replay_in')
            shutil.copy(_d / 'submission.csv', W / ('submission_lam%03d.csv' % int(round(_lam * 100))))
        except Exception as e:
            print('ladder', _lam, 'failed:', repr(e), flush=True)
else:
    print('expA215: no submission_pre_n1c.csv, ladder skipped', flush=True)
'''


def main():
    nb = json.loads((SRC / NB).read_text(encoding='utf-8'))
    cells = nb['cells']
    src = lambda i: ''.join(cells[i]['source'])
    find = lambda key: next(i for i, c in enumerate(cells) if c['cell_type'] == 'code' and key in ''.join(c['source']))
    sess, fro, ovl, n1c = find('Session: paths, run mode'), find('FROZEN_B64'), find('def _apex_extlib_overlay'), find('def _n1c(')
    s = src(sess)
    a = "COMP = next((p for p in (INPUT / 'competitions/enveda-CASMI26-molecule-id-mass-spectra',"
    assert s.count(a) == 1
    cells[sess]['source'] = s.replace(a, "COMP = next((p for p in (Path('/kaggle/working/replay_comp'), "
                                         "INPUT / 'competitions/enveda-CASMI26-molecule-id-mass-spectra',").splitlines(keepends=True)
    cells[fro]['source'] = B.patch_frozen(src(fro)).splitlines(keepends=True)
    t = src(n1c)
    a = "    _n1c(LAM=0.35, TAU=0.6)\n"
    assert t.count(a) == 1, 'n1c call'
    cells[n1c]['source'] = t.replace(a, "    _n1c(inp='/kaggle/working/replay_comp', LAM=0.35, TAU=0.6)   # expA215 replay\n").splitlines(keepends=True)
    o = src(ovl)
    a = "    _apex_extlib_overlay()\n"
    assert o.count(a) == 1, 'overlay call'
    cells[ovl]['source'] = o.replace(a, "    _apex_extlib_overlay(inp='/kaggle/working/replay_in')   # expA215 replay\n").splitlines(keepends=True)
    # expA214's scorer without its child-098 block (child-100 has no rank-2 band to switch off)
    sc = B.SCORE_CELL
    i0, i1 = sc.index('# child-098 = same overlay'), sc.index('_te = rdMolStandardize')
    sc = sc[:i0] + sc[i1:]
    mk = lambda t: dict(cell_type='code', execution_count=None, metadata={}, outputs=[], source=t.splitlines(keepends=True))
    cells.insert(sess, mk(B.REPLAY_CELL))
    cells.append(mk(LADDER_CELL))
    cells.append(mk(sc))
    for c in cells:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), 'cell', 'exec')
    DST.mkdir(exist_ok=True)
    (DST / OUT_NB).write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
    meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id=f'{OWNER}/enveda-exp215-c100-replay', title='enveda exp215 c100 replay', code_file=OUT_NB,
                is_private=True)
    (DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    print('built', DST, '| cells', len(cells), '| id', meta['id'], '| gpu', meta.get('enable_gpu'),
          '| datasets', len(meta['dataset_sources']), '| kernels', meta.get('kernel_sources'))


if __name__ == '__main__':
    main()
