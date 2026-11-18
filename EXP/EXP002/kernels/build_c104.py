"""D-2026-11-18-02: child-104 = child-100 (public rogersjohnson l4-lam035, 0.492) with child-096's frozen pipeline payload.

child-100's FROZEN_B64 differs from child-094's in one place only (frozen code cell 24, `PC_N1 = 5000` vs `15000`, asserted
below). child-096's payload = child-094's + the expA195 M45 PubChem mass band (build_c096_c097.py). So child-104 carries our two
HOLD-180-validated PubChem-channel changes on top of the public 0.492 notebook:
  - PC_N1 5,000 -> 15,000 (expA182 A1: H +0.0215 [+0.0177, +0.0255], N +0.0076 [+0.0051, +0.0105], rank-1 +25 / -0)
  - M45 band (expA195: +0.0039 [+0.0023, +0.0055] over A1, rank-1 0 / 0)
Every notebook cell except the pinned-sources cell is byte-identical to child-100; in that cell only the FROZEN_B64 / FROZEN_SHA256
literals change, and the decoded frozen notebook equals child-100's except frozen code cell 24 (asserted).
    python EXP/EXP002/kernels/build_c104.py"""
import base64, hashlib, json, re
from pathlib import Path

K = Path(__file__).resolve().parent
P_DIR, P_SLUG = 'c100_net_lam035', 'enveda-exp002-c100-net-lam035'
D_DIR, D_SLUG = 'c096_m1_midx_nens_mass_mb45', 'enveda-exp002-c096-m1-midx-nens-mass-mb45'
O_DIR, O_SLUG = 'c104_net_lam035_pcn15k_mb45', 'enveda-exp002-c104-net-lam035-pcn15k-mb45'
MSG = ('exp002 child-104 = child-100 (public rogersjohnson l4-lam035, 0.492) + our PubChem-channel changes from child-096: '
       'pass-2 shortlist PC_N1 5,000 -> 15,000 (expA182 A1, HOLD-180 +0.0215 [+0.0177, +0.0255]) and the 4.5 ppm mass band '
       '(expA195 M45, +0.0039 [+0.0023, +0.0055]); private-oriented; D-2026-11-18-02')
src = lambda c: ''.join(c['source'])
B64 = re.compile(r"FROZEN_B64 = '([A-Za-z0-9+/=]+)'")
SHA = re.compile(r"FROZEN_SHA256 = '([0-9a-f]{64})'")


def pinned(nb):
    hits = [j for j, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and 'FROZEN_B64 = ' in src(c)]
    assert len(hits) == 1
    cell = src(nb['cells'][hits[0]])
    b64, sha = B64.search(cell).group(1), SHA.search(cell).group(1)
    raw = base64.b64decode(b64)
    assert hashlib.sha256(raw).hexdigest() == sha
    return hits[0], cell, b64, sha, raw


def frozen_code(raw):
    return [src(c) for c in json.loads(raw)['cells'] if c['cell_type'] == 'code']


def main():
    par = json.loads((K / P_DIR / f'{P_SLUG}.ipynb').read_text(encoding='utf-8'))
    don = json.loads((K / D_DIR / f'{D_SLUG}.ipynb').read_text(encoding='utf-8'))
    pi, pcell, pb64, psha, praw = pinned(par)
    _, _, db64, dsha, draw = pinned(don)
    fp, fd = frozen_code(praw), frozen_code(draw)
    assert len(fp) == len(fd) == 46
    assert [i for i, (a, b) in enumerate(zip(fp, fd)) if a != b] == [24]
    assert fp[24].count('PC_N1 = 5000') == 1 and 'MB_BAND' not in fp[24]
    assert fd[24].count('PC_N1 = 15000') == 1 and fd[24].count('MB_CENTER, MB_BAND = -1.5, 4.5') == 1
    # donor cell 24 = parent cell 24 with exactly the two changes
    from build_c096_c097 import INSERT, ANCHOR_LINE
    assert fp[24].replace('PC_N1 = 5000', 'PC_N1 = 15000', 1).replace(ANCHOR_LINE, INSERT + ANCHOR_LINE, 1) == fd[24]
    # the rest of the frozen notebook (markdown, metadata) is identical too
    a, b = json.loads(praw), json.loads(draw)
    assert len(a['cells']) == len(b['cells'])
    assert [j for j, (x, y) in enumerate(zip(a['cells'], b['cells'])) if x != y] == \
        [j for j, c in enumerate(a['cells']) if c['cell_type'] == 'code'][24:25]
    cell = pcell.replace(pb64, db64).replace(psha, dsha)
    assert cell.count(db64) == 1 and cell.count(dsha) == 1 and pb64 not in cell
    nb = json.loads(json.dumps(par))
    nb['cells'][pi]['source'] = cell.splitlines(True)
    code0 = [src(c) for c in par['cells'] if c['cell_type'] == 'code']
    code1 = [src(c) for c in nb['cells'] if c['cell_type'] == 'code']
    assert [j for j, (x, y) in enumerate(zip(code0, code1)) if x != y] == [code0.index(pcell)]
    assert [src(c) for c in par['cells'] if c['cell_type'] != 'code'] == [src(c) for c in nb['cells'] if c['cell_type'] != 'code']
    for s in code1:
        compile(s, 'cell', 'exec')
    out = K / O_DIR
    out.mkdir(exist_ok=True)
    (out / f'{O_SLUG}.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    meta = json.loads((K / P_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id=f'rafiurrahman01/{O_SLUG}', title=O_SLUG.replace('-', ' '), code_file=f'{O_SLUG}.ipynb', is_private=True)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    (out / 'message.txt').write_text(MSG + '\n', encoding='utf-8')
    print('built', O_DIR, '| FROZEN_SHA256', psha[:12], '->', dsha[:12], '| sources', meta['dataset_sources'], meta.get('kernel_sources'))


if __name__ == '__main__':
    main()
