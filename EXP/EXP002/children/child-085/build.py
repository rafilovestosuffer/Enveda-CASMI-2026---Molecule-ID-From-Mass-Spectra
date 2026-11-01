"""child-085 (D-2026-11-01-04): child-084 (busyaprime m1 fork + PC_N1 15,000) + baidalinadilzhan's MIDX final layer
(public notebook casmi26-midx-exact-dedup-fill-0-479, pulled with the official CLI on 1 Nov 2026): ranks 2-25 re-scored
by RRF on baseline / neural ranks plus the PubChem documentation prior (POP 0.10 / SPEC 0.05 gated at library 0.87 /
NP 0.02), the pipeline leader pinned at rank 2 after a fragment-check leader move, metric-exact InChIKey14 dedup and
outsider fill. Rank 1 is m1's (fragment check on V2) unchanged. Labelled public-tuned and post-hoc (Pick B clump-parity
slot only).

    python EXP/EXP002/children/child-085/build.py  -> EXP/EXP002/kernels/c085_m1_pcn15k_midx (rafiurrahman01, commit smoke)

Changes against child-084, all asserted:
  1. The configuration cell gains MIDX's six constants after FRAG_ON_V2 (values copied unchanged).
  2. The merge cell (def pxm_merge) is replaced by MIDX's final-layer cell, copied unchanged except the box-drawing
     comment characters, which the source stores double-encoded (cp1251 round trip restores them; code is identical).
  3. The NOTICE markdown cell names child-085 and credits MIDX.
Every other code cell is byte-identical to child-084 (so the PC_N1 15,000 pin is kept).
"""
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = ROOT / 'EXP/EXP002/kernels/c084_m1_pcn15k'
SRC_NB = SRC / 'enveda-exp002-c084-m1-pcn15k.ipynb'
MIDX_NB = Path(glob.glob(str(ROOT / 'tmp/pub_1101/midx/*.ipynb'))[0])
OUT = ROOT / 'EXP/EXP002/kernels/c085_m1_pcn15k_midx'
SLUG = 'enveda-exp002-c085-m1-pcn15k-midx'
ANCHOR = 'FRAG_ON_V2 = True'
CONSTS = """
# InChIKey-14 deduplication and the MIDX final layer (baidalinadilzhan, casmi26-midx-exact-dedup-fill-0-479), unchanged:
# documentation-prior weights on ranks 2-25 (0.10 / 0.05 / 0.02), spectral-library bonus only for molecules whose best
# library match reaches LIB_HIT_GATE, the pipeline's leader pinned at rank 2 after a fragment-check leader move,
# metric-exact deduplication and empty slots filled with scored outside candidates.
ENABLE_K14_DEDUP = True
POP_W, SPEC_W, NP_W = 0.10, 0.05, 0.02
LIB_HIT_GATE = 0.87
PIN_OLD_LEADER = True
OUTSIDER_FILL = True
"""
NOTICE = """> **child-085 (D-2026-11-01-04), team CUET_AL_Masaar.** A fork of busyaprime's public notebook
> [LB 0.477 · Two 0.472 Fixes, Merged the Right Way](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)
> (variant m1), pulled with the official Kaggle CLI on 30 Oct 2026, with two changes:
> 1. inside the embedded public 0.465 pipeline the PubChem-only channel's pass-2 shortlist is widened from
>    `PC_N1 = 5000` to `PC_N1 = 15000` (child-084; the pipeline's SHA-256 pin updated to match);
> 2. the final merge cell is Baidalin Adilzhan's MIDX final layer, copied unchanged from
>    [casmi26 midx exact dedup fill [0.479]](https://www.kaggle.com/code/baidalinadilzhan/casmi26-midx-exact-dedup-fill-0-479)
>    (pulled 1 Nov 2026), with its configuration constants.
> Every other code cell is byte-identical to the source. All credits and licences below (sections 6 and 8) are the
> original authors'. The datasets `sanpier/catalogue-experiment-saner` and `metric/rdkit-2026-3-3-wheel` are not
> attached, because neither the m1 source nor the MIDX layer reads them.
"""
MSG = ('exp002 child-085 = child-084 (m1 fork + PC_N1 15,000) + baidalinadilzhan MIDX final layer on ranks 2-25 '
       '(doc prior 0.10/0.05/0.02, leader pin, k14 dedup + outsider fill), copied unchanged; public-tuned, post-hoc, '
       'Pick B clump parity; D-2026-11-01-04')


def main():
    nb = json.loads(SRC_NB.read_text(encoding='utf-8'))
    meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    mx = json.loads(MIDX_NB.read_text(encoding='utf-8'))
    code0 = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']

    hits = [i for i, c in enumerate(mx['cells']) if c['cell_type'] == 'code' and 'def pxm_merge' in ''.join(c['source'])]
    assert len(hits) == 1, hits
    layer_raw = ''.join(mx['cells'][hits[0]]['source'])
    layer = layer_raw.encode('cp1251').decode('utf-8')
    assert [l for l in layer_raw.splitlines() if not l.lstrip().startswith('#')] == \
           [l.encode('cp1251').decode('utf-8') for l in layer_raw.splitlines() if not l.lstrip().startswith('#')]
    assert 'POP_W * (p_val / 20.0)' in layer and 'PIN_OLD_LEADER' in layer and 'SUBMISSION READY' in layer

    cfg = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and ANCHOR in ''.join(c['source'])]
    mrg = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and 'def pxm_merge' in ''.join(c['source'])]
    assert len(cfg) == 1 and len(mrg) == 1, (cfg, mrg)
    s = ''.join(nb['cells'][cfg[0]]['source'])
    assert s.count(ANCHOR) == 1 and 'POP_W' not in s
    i = s.index(ANCHOR) + len(ANCHOR); j = s.index('\n', i) + 1
    nb['cells'][cfg[0]]['source'] = (s[:j] + CONSTS + s[j:]).splitlines(True)
    nb['cells'][mrg[0]]['source'] = layer.splitlines(True)
    assert nb['cells'][0]['cell_type'] == 'markdown' and 'child-084' in ''.join(nb['cells'][0]['source'])
    nb['cells'][0]['source'] = NOTICE.splitlines(True)

    code1 = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    changed = [k for k, (x, y) in enumerate(zip(code0, code1)) if x != y]
    assert len(code0) == len(code1) and len(changed) == 2, changed
    for c in code1:
        compile(c, 'cell', 'exec')
    ns = {}
    exec(CONSTS, ns)
    assert (ns['POP_W'], ns['SPEC_W'], ns['NP_W'], ns['LIB_HIT_GATE']) == (0.10, 0.05, 0.02, 0.87)

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{SLUG}.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    meta = dict(meta, id=f'rafiurrahman01/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb')
    (OUT / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    (OUT / 'message.txt').write_text(MSG + '\n', encoding='utf-8')
    print('built', OUT.name, '| config cell', cfg[0], '| merge cell', mrg[0], '| code cells changed', changed,
          '| datasets', len(meta['dataset_sources']))


if __name__ == '__main__':
    main()
