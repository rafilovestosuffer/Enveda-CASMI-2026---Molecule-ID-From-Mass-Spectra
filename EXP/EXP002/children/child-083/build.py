"""child-083 (D-2026-10-31-04): unchanged, attributed fork of busyaprime's public 0.477 notebook (variant m1), the
clump-parity control for final Pick B. Public-tuned and post-hoc by construction.

    python EXP/EXP002/children/child-083/build.py      -> EXP/EXP002/kernels/c083_pub477_m1 (rafiurrahman01)

Source: source/lb-0-477-two-0-472-fixes-merged-the-right-way.ipynb, pulled with the official CLI on 30 Oct 2026
(09:28-09:42 UTC). Every code cell stays byte-identical (asserted). Only two changes:
  1. one markdown NOTICE cell at the top (attribution and decision id);
  2. dataset_sources drop sanpier/catalogue-experiment-saner: its licence reads "unknown", and the notebook's own
     credits table says "this run does not read it".
The docker image pin, competition source and every other dataset are the source's.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SRC = HERE / 'source' / 'lb-0-477-two-0-472-fixes-merged-the-right-way.ipynb'
SRC_META = HERE / 'source' / 'kernel-metadata.json'
SRC_SHA = 'ef88fe151bf99fac82c8e3ad4b401d20aa0b6626880a7c3a8ed53a9022e0f938'
OUT = ROOT / 'EXP' / 'EXP002' / 'kernels' / 'c083_pub477_m1'
SLUG = 'enveda-exp002-c083-pub477-m1'
DROP = 'sanpier/catalogue-experiment-saner'
NOTICE = """> **child-083 (D-2026-10-31-04), team CUET_AL_Masaar.** This is an unchanged fork of busyaprime's public notebook
> [LB 0.477 · Two 0.472 Fixes, Merged the Right Way](https://www.kaggle.com/code/busyaprime/lb-0-477-two-0-472-fixes-merged-the-right-way)
> (variant m1), pulled with the official Kaggle CLI on 30 Oct 2026. Every code cell is byte-identical to that source.
> It runs as a clump-parity control. All credits and licences below (sections 6 and 8) are the original authors'.
> The only other change: the dataset `sanpier/catalogue-experiment-saner` is not attached, because the source's own
> credits table says this run does not read it.
"""
MSG = ('exp002 child-083 = unchanged attributed fork of busyaprime m1 (LB 0.477 Two 0.472 Fixes, Merged the Right Way): '
       'Spectral Parallax fragment-check leader moves on the V2 order, ranks 2-25 from CUSTOM 0.25/0.75; clump-parity '
       'control for Pick B, public-tuned, post-hoc; D-2026-10-31-04')


def main():
    raw = SRC.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SRC_SHA, 'source notebook changed'
    nb = json.loads(raw.decode('utf-8'))
    src_meta = json.loads(SRC_META.read_text(encoding='utf-8'))
    code = [c['source'] for c in nb['cells'] if c['cell_type'] == 'code']
    nb['cells'].insert(0, dict(cell_type='markdown', metadata={}, source=NOTICE.splitlines(True)))
    assert [c['source'] for c in nb['cells'] if c['cell_type'] == 'code'] == code
    assert DROP in src_meta['dataset_sources']
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f'{SLUG}.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    meta = dict(id=f'rafiurrahman01/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb',
                language='python', kernel_type='notebook', is_private=True, enable_gpu=True, enable_tpu=False,
                enable_internet=False, dataset_sources=[d for d in src_meta['dataset_sources'] if d != DROP],
                kernel_sources=[], competition_sources=src_meta['competition_sources'], model_sources=[],
                docker_image=src_meta['docker_image'], machine_shape='NvidiaTeslaT4')
    (OUT / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    (OUT / 'message.txt').write_text(MSG + '\n', encoding='utf-8')
    back = json.loads((OUT / f'{SLUG}.ipynb').read_text(encoding='utf-8'))
    assert [c['source'] for c in back['cells'] if c['cell_type'] == 'code'] == code
    print('built', OUT, '| code cells', len(code), 'unchanged | datasets', len(meta['dataset_sources']))


if __name__ == '__main__':
    main()
