"""child-112 = public goodpjw2008 0.505 notebook (23 Nov version) with SPEC_W 0.12 -> 0.0 (compliance twin), 23 Nov 2026.

Source: `kaggle kernels pull goodpjw2008/enveda-casmi-stack-npx-e180x-1-1-lb-0-505 -m` (official CLI) at 06:30 UTC 23 Nov,
copied unchanged to EXP/EXP002/kernels/src_goodpjw_0505_1123/. The author's headline cites submission 58749432 at public
0.505 (kozykappa's NPX notebook, which is goodpjw2008's 0.501 version + kozykappa's NPX cell, also shows 0.505); the
official leaderboard (06:22 UTC 23 Nov) shows team goodpjw2008 best 0.505 and team kozykappa [dsmlkz] best 0.505.
Against child-111's source (goodpjw2008 0.501, 22 Nov, sha 6bf86866...) the code cells are:
  - cells 1-21 byte-identical (cell 0 = figure, reads no input, writes no file, changed);
  - new cell 22 NPX (kozykappa, verbatim): LightGBM p(natural product | structure) trained inside the kernel (seed 0) on
    natural_products.parquet (COCONUT / LOTUS / NPAtlas, attached table) against enveda-180 train structures; re-orders
    ranks 2-25 by -1.5 ln(rank) + 0.35 clip(logit p); rank 1 moves only if the leader has p < 0.02 and is in no NP table
    while a table NP with p > 0.6 sits on ranks 2-5; gated (held-out AUC >= 0.9, median p of the 250 enveda-np-examples
    >= 0.6); fails closed; a commit run keeps submission.csv byte-identical;
  - cell 23 E180X 1.1 replaces E180X 1.0: tier A adds non-NP structures recorded only by pluskal_ms2 or only by
    drug_plus; structures recorded by >= 2 public libraries other than enveda-180 are never moved.
Kernel metadata (datasets, kernel source, docker image, T4, internet off) is identical to child-111's source.
child-112 applies the D-2026-11-21-02 edit: SPEC_W 0.12 -> 0.0 in the one code cell that holds the literal, every other
cell byte-identical to the pulled source.

    python EXP/EXP002/kernels/build_c112_npx_specw0.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'EXP/EXP002/kernels/src_goodpjw_0505_1123'
SRC_NB = SRC / 'enveda-casmi-stack-npx-e180x-1-1-lb-0-505.ipynb'
SRC_SHA = 'a7e9b7f609ed56a24e67d90eea23ed522e5fe9ec21da9de4fb04f73e1d45eddb'
P111 = ROOT / 'EXP/EXP002/kernels/src_goodpjw_0501_1122'
P111_NB = P111 / 'enveda-casmi-stack-aprior-uniq-lb-0-498.ipynb'
P111_SHA = '6bf868662d051e1bde7930f0d6ba7f087ad37d2ce514d7fc56c9c9740b48e5f5'
OLD = 'POP_W, SPEC_W, NP_W = 0.12, 0.12, 0.12'
NEW = 'POP_W, SPEC_W, NP_W = 0.12, 0.0, 0.12   # child-112: SPEC_W 0.12 -> 0.0 (NIST-MSDC depositor flag unused)'
SLUG = 'enveda-exp002-c112-npx-specw0'
MSG = ('exp002 child-112 = public goodpjw2008 0.505 notebook (child-111 source + kozykappa NPX: in-kernel LightGBM '
       'natural-product likeness re-orders ranks 2-25, gated, fails closed + E180X 1.1: common-compound exemption, '
       'pluskal_ms2 / drug_plus-only non-NP to the end) with SPEC_W 0.12 -> 0.0 (PubChem src_spectral_library flag with '
       'NIST-MSDC depositors unused); compliance twin of the new public frontier.')


def code_cells(nb):
    return [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']


def main():
    raw = SRC_NB.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SRC_SHA, 'pulled 0.505 notebook changed'
    assert hashlib.sha256(P111_NB.read_bytes()).hexdigest() == P111_SHA, 'child-111 source notebook changed'
    a = code_cells(json.loads(P111_NB.read_text(encoding='utf-8')))
    nb = json.loads(raw.decode('utf-8'))
    b = code_cells(nb)
    assert len(a) == 23 and len(b) == 24, (len(a), len(b))
    assert a[1:22] == b[1:22], 'cells 1-21 differ from child-111 source'
    assert b[22].startswith('# ===== ours: NPX') and '_NPX_ON = True' in b[22] and 'fails closed' in b[22].lower()
    assert b[23].startswith('# ===== Ours: E180X 1.1') and '_EX_VERSION = "1.1.0"' in b[23] and '_EX_VERSION = "1.0.0"' in a[22]
    meta0 = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    m111 = json.loads((P111 / 'kernel-metadata.json').read_text(encoding='utf-8'))
    for k in ('dataset_sources', 'kernel_sources', 'competition_sources', 'model_sources', 'docker_image',
              'machine_shape', 'enable_gpu', 'enable_internet'):
        x, y = meta0.get(k), m111.get(k)
        assert (sorted(x or []) == sorted(y or [])) if isinstance(x, list) else x == y, f'metadata differs: {k}'
    assert meta0['enable_gpu'] and not meta0['enable_internet']
    hits = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and OLD in ''.join(c['source'])]
    assert len(hits) == 1, hits
    ci = hits[0]
    src = ''.join(nb['cells'][ci]['source'])
    assert src.count(OLD) == 1
    src = src.replace(OLD, NEW)
    compile(src, f'cell{ci}', 'exec')
    nb['cells'][ci]['source'] = src.splitlines(keepends=True)
    parent = json.loads(raw.decode('utf-8'))
    for owner, sub in (('rafiurrahman01', SLUG), ('rhrhrhrhrh', 'rhrh-' + SLUG)):
        out = ROOT / f'EXP/EXP002/kernels/{sub}'
        out.mkdir(parents=True, exist_ok=True)
        (out / f'{SLUG}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + chr(10), encoding='utf-8')
        back = json.loads((out / f'{SLUG}.ipynb').read_text(encoding='utf-8'))
        diff = [i for i, (p, q) in enumerate(zip(parent['cells'], back['cells']))
                if ''.join(p['source']) != ''.join(q['source'])]
        assert diff == [ci] and len(back['cells']) == len(parent['cells']), diff
        meta = {k: v for k, v in meta0.items() if k != 'id_no'}
        meta.update(id=f'{owner}/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True)
        (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
        (out / 'message.txt').write_text(MSG, encoding='utf-8')
        print('built', out.relative_to(ROOT), 'changed cell', diff)


if __name__ == '__main__':
    main()
