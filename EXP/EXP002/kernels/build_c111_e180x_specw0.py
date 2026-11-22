"""child-111 = public goodpjw2008 0.501 notebook (22 Nov version) with SPEC_W 0.12 -> 0.0 (compliance twin), 22 Nov 2026.

Source: `kaggle kernels pull goodpjw2008/enveda-casmi-stack-aprior-uniq-lb-0-498 -m` (official CLI) at 16:29 UTC 22 Nov,
copied unchanged to EXP/EXP002/kernels/src_goodpjw_0501_1122/. The author's headline cites submission 58713970 at public
0.501; the official leaderboard (16:28 UTC 22 Nov) shows team goodpjw2008 best 0.501 (rank 82). Against child-109 (the
author's 21 Nov 0.498 version, sha d368b182...) the code cells are:
  - cells 1-17 byte-identical (cell 0 = figure, reads no input, writes no file, changed);
  - child-109's FR 3-25 cell (learned fragment re-ranker, ranks 1-2 locked) moved AFTER the P5 tail (omerfarukmerey /
    Arsokan "fp5", public 0.500), unchanged except a session guard (skip past 8.2 h);
  - APRIOR and UNIQ cells byte-identical;
  - new last cell E180X: candidates whose InChIKey-14 is an enveda-180 train structure that is not a natural product
    (not in the pool's COCONUT keys or the attached natural-product table) move to the end of every list (rank 1 too);
    other train-only non-NP structures move to the end of ranks 2-25. Reads only train.parquet and already-attached
    datasets; no candidate is added or dropped; a commit run leaves submission.csv byte-identical.
Kernel metadata (datasets, kernel source, docker image, T4, internet off) is identical to child-109's.
child-111 applies the child-108 / child-110 edit (D-2026-11-21-02): SPEC_W 0.12 -> 0.0 in the one code cell that holds the
literal, every other cell byte-identical to the pulled source.

    python EXP/EXP002/kernels/build_c111_e180x_specw0.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'EXP/EXP002/kernels/src_goodpjw_0501_1122'
SRC_NB = SRC / 'enveda-casmi-stack-aprior-uniq-lb-0-498.ipynb'
SRC_SHA = '6bf868662d051e1bde7930f0d6ba7f087ad37d2ce514d7fc56c9c9740b48e5f5'
C109 = ROOT / 'EXP/EXP002/kernels/enveda-exp002-c109-aprior-uniq'
C109_SHA = 'd368b1829f339d6d371698fa8057a9758ddd619401483f26e5802c67d7d004d8'
OLD = 'POP_W, SPEC_W, NP_W = 0.12, 0.12, 0.12'
NEW = 'POP_W, SPEC_W, NP_W = 0.12, 0.0, 0.12   # child-111: SPEC_W 0.12 -> 0.0 (NIST-MSDC depositor flag unused)'
SLUG = 'enveda-exp002-c111-e180x-specw0'
MSG = ('exp002 child-111 = public goodpjw2008 0.501 notebook (child-109 + FR 3-25 after the P5 tail [omerfarukmerey 0.500] '
       '+ E180X: enveda-180 non-natural-product structures to the end of every list) with SPEC_W 0.12 -> 0.0 (PubChem '
       'src_spectral_library flag with NIST-MSDC depositors unused); compliance twin of the new public frontier.')


def code_cells(nb):
    return [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']


def main():
    raw = SRC_NB.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SRC_SHA, 'pulled 0.501 notebook changed'
    c109_nb = next(C109.glob('*.ipynb'))
    assert hashlib.sha256(c109_nb.read_bytes()).hexdigest() == C109_SHA, 'child-109 notebook changed'
    a = code_cells(json.loads(c109_nb.read_text(encoding='utf-8')))
    nb = json.loads(raw.decode('utf-8'))
    b = code_cells(nb)
    assert len(a) == 22 and len(b) == 23, (len(a), len(b))
    assert a[1:18] == b[1:18], 'cells 1-17 differ from child-109'
    assert a[19] == b[18] and 'P5 tail' in b[18], 'P5 cell moved or changed'
    guard = b[19].split('\n', 7)
    assert 'Arsokan fp5' in b[19]
    moved = b[19].replace(
        "    if globals().get('PIPELINE_DONE') and not _FP5_SKIP:", "    if globals().get('PIPELINE_DONE'):")
    moved = moved[moved.index('# ── H-A-111 s2c follow-up'):]
    assert moved == a[18], 'FR 3-25 cell changed beyond the fp5 guard'
    assert a[20:22] == b[20:22], 'APRIOR / UNIQ cells differ'
    assert 'E180X' in b[22] and '_EX_ON = True' in b[22]
    meta0 = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    m109 = json.loads((C109 / 'kernel-metadata.json').read_text(encoding='utf-8'))
    for k in ('dataset_sources', 'kernel_sources', 'competition_sources', 'docker_image', 'machine_shape',
              'enable_gpu', 'enable_internet'):
        x, y = meta0.get(k), m109.get(k)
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
