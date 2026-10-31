"""child-084 (D-2026-10-31-07): child-083 (unchanged busyaprime m1 fork) + PC_N1 5,000 -> 15,000 inside m1's embedded
public 0.465 pipeline (the PubChem-only channel's pass-2 shortlist; expA182 arm A1, D-2026-10-29-08 / D-2026-10-31-05).

    python EXP/EXP002/children/child-084/build.py
      -> EXP/EXP002/kernels/c084_m1_pcn15k        (rafiurrahman01, commit smoke; queued only after the k4 timing gate)
      -> EXP/EXP002/kernels/c084_m1_pcn15k_full   (rafiurrahman01 timing dry run, D-2026-10-31-08: KAGGLE_IS_COMPETITION_RERUN
                                                   forced, all 400 visible molecules, runtime gate <= 27,000 s; never submitted)

Changes against child-083, all asserted:
  1. FROZEN_B64 (cell with the pinned sources): the decoded pipeline notebook differs only in the one literal
     'PC_N1 = 5000' -> 'PC_N1 = 15000' (it occurs once); FROZEN_SHA256 is the new notebook's hash.
  2. The NOTICE markdown cell names child-084.
  3. timing copy only: one first code cell sets KAGGLE_IS_COMPETITION_RERUN=1 and prints C84_FULL.
Every other code cell is byte-identical to child-083.
"""
import base64
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT / 'EXP/EXP002/kernels/c083_pub477_m1'
SRC_NB = SRC / 'enveda-exp002-c083-pub477-m1.ipynb'
OUT = ROOT / 'EXP/EXP002/kernels/c084_m1_pcn15k'
OUT_K4 = ROOT / 'EXP/EXP002/kernels/c084_m1_pcn15k_full'
SLUG = 'enveda-exp002-c084-m1-pcn15k'
SLUG_K4 = 'enveda-exp002-c084-m1-pcn15k-full'
OLD, NEW = b'PC_N1 = 5000', b'PC_N1 = 15000'
NOTICE = """> **child-084 (D-2026-10-31-07), team CUET_AL_Masaar.** A fork of busyaprime's public notebook
> [LB 0.477 · Two 0.472 Fixes, Merged the Right Way](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)
> (variant m1), pulled with the official Kaggle CLI on 30 Oct 2026. One change: inside the embedded public 0.465
> pipeline, the PubChem-only channel's pass-2 shortlist is widened from `PC_N1 = 5000` to `PC_N1 = 15000` (and the
> pipeline's SHA-256 pin is updated to match). Every other code cell is byte-identical to the source.
> All credits and licences below (sections 6 and 8) are the original authors'. The dataset
> `sanpier/catalogue-experiment-saner` is not attached, because the source's own credits table says this run does not read it.
"""
MSG = ('exp002 child-084 = child-083 (busyaprime m1 fork) + PubChem-only channel pass-2 shortlist PC_N1 5,000 -> 15,000 '
       'in the embedded 0.465 pipeline (expA182 arm A1 PASS; displacement check 0 / 2,818); Pick B base; D-2026-10-31-07')
K4_CELL = ("# child-084 full-size timing dry run (D-2026-10-31-07 / -08): run every stage on all 400 visible molecules, as the\n"
           "# scoring rerun would. Never submitted.\n"
           "import os\nos.environ['KAGGLE_IS_COMPETITION_RERUN'] = '1'\nprint('C84_FULL rerun forced', flush=True)\n")


def patch_sources(cell):
    m_b64 = re.search(r"FROZEN_B64 = '([A-Za-z0-9+/=]+)'", cell)
    m_sha = re.search(r"FROZEN_SHA256 = '([0-9a-f]{64})'", cell)
    assert m_b64 and m_sha and cell.count('FROZEN_B64 = ') == 1 and cell.count('FROZEN_SHA256 = ') == 1
    raw = base64.b64decode(m_b64.group(1))
    assert hashlib.sha256(raw).hexdigest() == m_sha.group(1), 'child-083 pin does not match its embedded notebook'
    assert raw.count(OLD) == 1, raw.count(OLD)
    new_raw = raw.replace(OLD, NEW)
    a, b = json.loads(raw), json.loads(new_raw)
    diff = [i for i, (x, y) in enumerate(zip(a['cells'], b['cells'])) if x != y]
    assert len(a['cells']) == len(b['cells']) and len(diff) == 1, diff
    assert ''.join(b['cells'][diff[0]]['source']).count('PC_N1 = 15000') == 1
    new_b64 = base64.b64encode(new_raw).decode('ascii')
    assert base64.b64decode(new_b64) == new_raw
    new_sha = hashlib.sha256(new_raw).hexdigest()
    out = cell.replace(m_b64.group(1), new_b64).replace(m_sha.group(1), new_sha)
    assert out.count(new_b64) == 1 and out.count(new_sha) == 1
    return out, diff[0], m_sha.group(1), new_sha


def write(out_dir, slug, owner, nb, src_meta):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f'{slug}.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    meta = dict(src_meta, id=f'{owner}/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
    (out_dir / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    return meta


def main():
    nb = json.loads(SRC_NB.read_text(encoding='utf-8'))
    src_meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    code0 = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    hits = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and 'FROZEN_B64 = ' in ''.join(c['source'])]
    assert len(hits) == 1, hits
    k = hits[0]
    cell, fcell, old_sha, new_sha = patch_sources(''.join(nb['cells'][k]['source']))
    nb['cells'][k]['source'] = cell.splitlines(True)
    assert nb['cells'][0]['cell_type'] == 'markdown' and 'child-083' in ''.join(nb['cells'][0]['source'])
    nb['cells'][0]['source'] = NOTICE.splitlines(True)
    code1 = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    changed = [i for i, (x, y) in enumerate(zip(code0, code1)) if x != y]
    assert len(code0) == len(code1) and len(changed) == 1, changed
    for s in code1:
        compile(s, 'cell', 'exec')
    meta = write(OUT, SLUG, 'rafiurrahman01', nb, src_meta)
    (OUT / 'message.txt').write_text(MSG + '\n', encoding='utf-8')
    k4 = json.loads(json.dumps(nb))
    k4['cells'].insert(1, dict(cell_type='code', execution_count=None, metadata={}, outputs=[], source=K4_CELL.splitlines(True)))
    write(OUT_K4, SLUG_K4, 'rafiurrahman01', k4, src_meta)
    print('built', OUT.name, 'and', OUT_K4.name, '| pinned-sources cell', k, '| embedded notebook cell', fcell,
          '| FROZEN_SHA256', old_sha[:12], '->', new_sha[:12], '| datasets', len(meta['dataset_sources']), meta['machine_shape'])


if __name__ == '__main__':
    main()
