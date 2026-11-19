"""Build a runtime check of child-100 (19 Nov 2026; copy of build_c099_runtime.py, D-2026-11-19-03): the full pipeline on the 400 visible test molecules on a T4.

Why: the m1 fork lineage (child-084..099) has two fixed runtime limits that the commit runs never exercise, because the
commit run takes the fast path: the tail rescue is skipped after TIME_GUARD_HOURS = 7.5 h, and the physical fragment
check (Spectral Parallax) gets at most PHYSICAL_POST_SECONDS = 1,500 s. alexchilton's public notebook reports that the
same V22-lineage code scores about 0.002 apart between reruns because its time guards trip on slow machines. Nobody has
measured the full 400-molecule runtime of our lineage. This check answers: total hours, per-stage time, parallax
coverage (did it stop at its 1,500 s cap?), and whether the tail rescue ran.

Changes against EXP/EXP002/kernels/c100_net_lam035 (nothing else):
  1. IS_RERUN forced True, so the commit run executes the full scoring path on the visible test.
  2. One appended cell writes /kaggle/working/runtime_check.json.
  3. Kernel id on account 2 (rhrhrhrhrh): a check, never queued or submitted.

child-100 addition: the report also keeps the ICEBERG / GLACIER chunk and status lines (coverage under ICE_BUDGET 5,400 s;
the visible test has 366 [M+H]+ molecules, the expA214 replay measured ~21 s per molecule).

The visible molecules are enveda-180 training molecules, so their exact spectra are in the pipeline's library. Library
shortcuts may make this run faster than the hidden rerun: read the result as a lower bound on runtime.
usage: python EXP/EXP002/kernels/build_c100_runtime.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / 'c100_net_lam035'
DST = HERE / 'c100_runtime_check'
NB = 'enveda-exp002-c100-net-lam035.ipynb'
OUT_NB = 'enveda-exp002-c100-runtime-check.ipynb'

OLD = "IS_RERUN = bool(os.getenv('KAGGLE_IS_COMPETITION_RERUN')) or TEST_SIGNATURE != '654e030e4173780e945252b4a5adf70b'"
NEW = "IS_RERUN = True   # RUNTIME CHECK (build_c100_runtime.py): full scoring path on the 400 visible molecules"

REPORT_CELL = r'''# RUNTIME CHECK report (build_c100_runtime.py)
import json, time, re
from pathlib import Path
_W = Path('/kaggle/working')
_rep = {'elapsed_h': round((time.time() - NB_T0) / 3600, 3),
        'time_guard_hours': TIME_GUARD_HOURS, 'physical_post_seconds': PHYSICAL_POST_SECONDS,
        'parallax': globals().get('PARALLAX_DIAGNOSTICS'), 'provenance': globals().get('PROVENANCE_REPORT'),
        'logs': {}}
for _p in sorted(_W.rglob('*.log')):
    try:
        _t = _p.read_text(errors='replace')
    except Exception:
        continue
    _rep['logs'][str(_p.relative_to(_W))] = {
        'bytes': len(_t),
        'skip_lines': [l.strip()[:200] for l in _t.splitlines() if re.search(r'skip|budget|guard|timeout|time limit|status ok|covered mols|n_mols_scored|PIPELINE CELL \d+ (START|DONE)|done \(|elapsed', l, re.I)][:120]}
for _f in ('apex_extlib_audit.json', 'merge_report.json', 'v8_report.json'):
    _q = _W / _f
    if _q.is_file():
        try:
            _rep[_f] = json.loads(_q.read_text())
        except Exception:
            pass
(_W / 'runtime_check.json').write_text(json.dumps(_rep, indent=2, default=str))
print('RUNTIME CHECK', json.dumps({k: _rep[k] for k in ('elapsed_h', 'parallax')}, default=str))
'''


def main():
    nb = json.loads((SRC / NB).read_text(encoding='utf-8'))
    hits = 0
    for c in nb['cells']:
        if c['cell_type'] != 'code':
            continue
        s = ''.join(c['source'])
        if OLD in s:
            s = s.replace(OLD, NEW)
            hits += 1
            c['source'] = s.splitlines(keepends=True)
    assert hits == 1, f'IS_RERUN line found {hits} times'
    nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
                        'source': REPORT_CELL.splitlines(keepends=True)})
    meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta['id'] = 'rhrhrhrhrh/enveda-exp002-c100-runtime-check'
    meta['title'] = 'enveda exp002 c100 runtime check'
    meta['code_file'] = OUT_NB
    DST.mkdir(exist_ok=True)
    (DST / OUT_NB).write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
    (DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    print('built', DST / OUT_NB, 'cells', len(nb['cells']))


if __name__ == '__main__':
    main()
