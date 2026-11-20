"""expA218 (20 Nov 2026): whole-pipeline replay of child-106 (public taeyangg4 0.495 fork) on the expA214/215 replay set.

Same replay set, replay cell, pinned-pipeline patches and scorer as build_c100_replay.py (expA215).
Changes against EXP/EXP002/kernels/c106_taeyang_0495 (nothing else):
  1. replay cell before the session cell; session cell reads replay_comp first (full scoring path);
  2. pinned pipeline: patch_frozen() from build_c099_replay.py (paths + the engine-2 assert);
  3. D-L1 network cell: test.parquet read from replay_comp (train.parquet still from /kaggle/input);
  4. ExtLib overlay call: reads replay_in (each query's own references removed from the GNPS rebuild and MassBank);
  5. snapshot cells: submission.csv copied before the network and after each layer
     (submission_s0_prenet / s1_net / s2_overlay / s3_fr / s4_p5 .csv);
  6. last cells: an ablation (overlay applied to the pre-network list -> submission_s2b_nonet_overlay.csv), then
     expA214's scorer (MRR@25 on the metric identity of every answer file, per-molecule ranks).
FR 3-25 reads COMP (= replay_comp); the P5 runner runs the patched pinned pipeline (its data path is replay_comp).
Limits as expA214/215: MassBank QTOF/QFT spectra, 226 molecules, the network sees only replay neighbours.
Paired layer comparisons only, never a public-score estimate.
usage: python EXP/EXP002/kernels/build_c106_replay.py [--owner rafiurrahman01]
"""
import json
import sys
from pathlib import Path

import build_c099_replay as B

HERE = Path(__file__).resolve().parent
SRC = HERE / 'c106_taeyang_0495'
DST = HERE / 'c106_replay'
NB = 'enveda-exp002-c106-taeyang-0495.ipynb'
OUT_NB = 'enveda-exp218-c106-replay.ipynb'
OWNER = sys.argv[sys.argv.index('--owner') + 1] if '--owner' in sys.argv else 'rafiurrahman01'


def snap(name):
    return (f"# -- expA218 snapshot: {name} --\n"
            "import shutil as _sh\nfrom pathlib import Path as _P\n"
            f"if globals().get('PIPELINE_DONE') and (_P('/kaggle/working') / 'submission.csv').exists():\n"
            f"    _sh.copy(_P('/kaggle/working') / 'submission.csv', _P('/kaggle/working') / 'submission_{name}.csv')\n"
            f"    print('expA218 snapshot {name}', flush=True)\n")


ABLATION_CELL = r'''# -- expA218 ablation: the same ExtLib overlay on the pre-network list (network contribution) --
import shutil
from pathlib import Path
W = Path('/kaggle/working')
try:
    if (W / 'submission_s0_prenet.csv').exists():
        _d = W / 'abl_nonet'; _d.mkdir(exist_ok=True)
        shutil.copy(W / 'submission_s0_prenet.csv', _d / 'submission.csv')
        if (W / 'frozen_candidate_evidence.parquet').exists():
            shutil.copy(W / 'frozen_candidate_evidence.parquet', _d / 'frozen_candidate_evidence.parquet')
        _apex_extlib_overlay(work=str(_d), inp='/kaggle/working/replay_in')
        shutil.copy(_d / 'submission.csv', W / 'submission_s2b_nonet_overlay.csv')
    else:
        print('expA218: no pre-network snapshot, ablation skipped', flush=True)
except Exception as e:
    print('expA218 ablation failed:', repr(e), flush=True)
for _n in ('n035net_audit.json', 'fr3to25_audit.json', 'p5tail_audit.json', 'p5tail_runner.log'):
    try:
        Path('/kaggle/working/replay_results').mkdir(exist_ok=True)
        if (W / _n).exists(): shutil.copy(W / _n, W / 'replay_results' / _n)
    except Exception as e:
        print('copy', _n, repr(e))
'''


def main():
    nb = json.loads((SRC / NB).read_text(encoding='utf-8'))
    cells = nb['cells']
    src = lambda i: ''.join(cells[i]['source'])
    find = lambda key: next(i for i, c in enumerate(cells) if c['cell_type'] == 'code' and key in ''.join(c['source']))
    sess, fro = find('Session: paths, run mode'), find('FROZEN_B64')
    net, ovl = find('_NNET_NOTEBOOK = True'), find('def _apex_extlib_overlay')
    fr, p5 = find('FR 3-25 rerank'), find('P5 tail fix')
    assert sess < fro < net < ovl < fr < p5, (sess, fro, net, ovl, fr, p5)
    s = src(sess)
    a = "COMP = next((p for p in (INPUT / 'competitions/enveda-CASMI26-molecule-id-mass-spectra',"
    assert s.count(a) == 1
    cells[sess]['source'] = s.replace(a, "COMP = next((p for p in (Path('/kaggle/working/replay_comp'), "
                                         "INPUT / 'competitions/enveda-CASMI26-molecule-id-mass-spectra',").splitlines(keepends=True)
    cells[fro]['source'] = B.patch_frozen(src(fro)).splitlines(keepends=True)
    t = src(net)
    a = '            files = sorted(Path(inp).rglob("test.parquet"),\n'
    assert t.count(a) == 1, 'network test path'
    cells[net]['source'] = t.replace(a, '            files = sorted(Path("/kaggle/working/replay_comp").rglob("test.parquet"),   # expA218 replay\n'
                                     ).splitlines(keepends=True)
    o = src(ovl)
    a = "    _apex_extlib_overlay()\n"
    assert o.count(a) == 1, 'overlay call'
    cells[ovl]['source'] = o.replace(a, "    _apex_extlib_overlay(inp='/kaggle/working/replay_in')   # expA218 replay\n").splitlines(keepends=True)
    f = src(fr)
    assert "globals()['COMP']" in f, 'FR reads COMP'
    sc = B.SCORE_CELL
    i0, i1 = sc.index('# child-098 = same overlay'), sc.index('_te = rdMolStandardize')
    sc = sc[:i0] + sc[i1:]
    mk = lambda t: dict(cell_type='code', execution_count=None, metadata={}, outputs=[], source=t.splitlines(keepends=True))
    # insert from the back so earlier indices stay valid
    cells.insert(p5 + 1, mk(snap('s4_p5')))
    cells.insert(fr + 1, mk(snap('s3_fr')))
    cells.insert(ovl + 1, mk(snap('s2_overlay')))
    cells.insert(net + 1, mk(snap('s1_net')))
    cells.insert(net, mk(snap('s0_prenet')))
    cells.insert(sess, mk(B.REPLAY_CELL))
    cells.append(mk(ABLATION_CELL))
    cells.append(mk(sc))
    for c in cells:
        if c['cell_type'] == 'code':
            compile(''.join(c['source']), 'cell', 'exec')
    DST.mkdir(exist_ok=True)
    (DST / OUT_NB).write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding='utf-8')
    meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id=f'{OWNER}/enveda-exp218-c106-replay', title='enveda exp218 c106 replay', code_file=OUT_NB,
                is_private=True)
    (DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    print('built', DST, '| cells', len(cells), '| id', meta['id'], '| gpu', meta.get('enable_gpu'),
          '| datasets', len(meta['dataset_sources']), '| kernels', meta.get('kernel_sources'))


if __name__ == '__main__':
    main()
