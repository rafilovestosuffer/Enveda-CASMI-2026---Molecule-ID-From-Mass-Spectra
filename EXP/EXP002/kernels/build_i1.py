"""child = one of our tier children + the public 'linked-neighbour analogue' cell (i1) appended as the LAST cell (30 Nov 2026).

Source of the change: public notebook mathleteutd/casmi26-virtual-nps-neighbour-analogues (= ishankarnick's 0.512 notebook + one
last cell; read 30 Nov 2026, notebook sha256 d3b71186...; Kaggle notebooks are Apache 2.0). The cell, pinned byte-for-byte in
i1_src/i1_cell_mathleteutd.py: for every pair of test molecules whose spectra match (modified cosine >= 0.6 on >= 6 peaks,
[M+H]+ / [M-H]- only) where one side's rank 1 has a library match >= 0.825 (frozen_candidate_evidence.parquet library_max)
and the other side has none, the 16 single edits of the confident answer whose mass fits the other side's precursor
(<= 10 ppm) go to the other side's rank 3, at most 2 per molecule (structures already lower in its list move up first);
ranks 1-2 never change. Any failure in the scoring rerun keeps the pipeline's submission.csv.

Changes to the source notebook (pinned by sha256), nothing else:
  1. + one code cell at the end, after the g2m cell (its header carries the credit; no markdown cell: child-137 + a markdown
     cell is 334 bytes over the push limit). The code cell holds the pinned i1 cell as
     zlib + base64 (the notebook is within 10 KB of Kaggle's 1 MiB push limit), checks its sha256 and execs it in the
     notebook's globals (it reads ROOT and IS_RERUN from there, as in the public notebook).
  2. the notebook is written as compact JSON (cell contents unchanged; saves ~3 KB).
  3. metadata: new slug / title; message. No new dataset (i1 reads test.parquet and the pipeline's own evidence file).
usage: python build_i1.py --child 141 --src enveda-exp002-c136-ps-v509-genmf-rank3 --slug enveda-exp002-c141-i1d-c136 --edits derive
"""
import argparse
import base64
import hashlib
import json
import shutil
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
CELL = HERE / 'i1_src' / 'i1_cell_mathleteutd.py'
CELL_SHA = 'e5b1e1aad902f467a245eccd96a07d346e4fa8c7dfd768acdd8dfe0a98696dcf'
SRC_SHA = {'enveda-exp002-c136-ps-v509-genmf-rank3': '4992bd74',
           'enveda-exp002-c137-ps-ownq': 'c315253d',
           'enveda-exp002-c138-ps512-genmf-rank3': '5200a2fa'}
G2M_HEAD = '# ---- GEN-S G2M (expA225 PASS branch)'
LIMIT = 1_048_576

ap = argparse.ArgumentParser()
ap.add_argument('--child', type=int, required=True)
ap.add_argument('--src', required=True, choices=sorted(SRC_SHA))
ap.add_argument('--slug', required=True)
ap.add_argument('--owner', default='rafiurrahman01')
ap.add_argument('--edits', choices=['i1', 'derive'], required=True,
                help="derive (D-2026-11-30-05): the cell's 16-edit table -> the virtual tier's derive.py table (46 one-step SMARTS, "
                     "pinned in i1_src/derive_edits.json from casmi/derive.py sha256 7c1e8c3a...), in table order; nothing else changes")
ap.add_argument('--rank', type=int, default=3, choices=[1, 2, 3], help='insert rank (I1_CFG rank); 3 = the public cell')
ap.add_argument('--maxper', type=int, default=2, choices=[1, 2], help='I1_CFG max_per_molecule; 2 = the public cell')
ap.add_argument('--did', default='D-2026-11-30-05', help='decision id named in the kernel message (the edit table stays D-2026-11-30-05)')
ap.add_argument('--trim-meta', action='store_true',
                help="drop notebook metadata 'casmi' / 'papermill' / 'kaggle' (no cell reads them) when the CLI upload is over 1 MiB")
args = ap.parse_args()

raw_cell = CELL.read_bytes()
assert hashlib.sha256(raw_cell).hexdigest() == CELL_SHA, 'pinned i1 cell changed'
assert b'\r' not in raw_cell
cell_src = raw_cell.decode('utf-8')
if args.edits == 'derive':
    EJ = HERE / 'i1_src' / 'derive_edits.json'
    assert hashlib.sha256(EJ.read_bytes()).hexdigest() == 'ad4fa9b1c9f90be9ee7b9ee32c5a41970d58e25583007da05e89f6342b434681'
    table = json.loads(EJ.read_text(encoding='utf-8'))
    assert len(table) == 46 and table['hexose_O'] == '[O;H1;!$(OC=O):1]>>[O:1]C1OC(CO)C(O)C(O)C1O'
    i0 = cell_src.index('I1_EDITS = {   # reaction SMARTS')
    i1 = cell_src.index('\n}\nI1_ADDUCT_MASS = ', i0) + 3
    new_block = ('I1_EDITS = {   # ours (D-2026-11-30-05): the virtual tier\'s derive.py one-step transform table (46 SMARTS, table order) '
                 'instead of the 16 edits\n' + ''.join(f'    {k!r}: {v!r},\n' for k, v in table.items()) + '}\n')
    cell_src = cell_src[:i0] + new_block + cell_src[i1:]
    ns = {}
    exec(compile(cell_src[:cell_src.index('def _i1_chem')], 'i1_head', 'exec'), ns)
    assert ns['I1_EDITS'] == table and ns['I1_CFG'] == {'tau': 0.6, 'min_peaks': 6, 'lib_conf': 0.825, 'ppm': 10.0, 'rank': 3,
                                                       'max_per_molecule': 2}
    raw_cell = cell_src.encode('utf-8')
    CELL_SHA = hashlib.sha256(raw_cell).hexdigest()
    print('derive edit table in; modified cell sha256', CELL_SHA)
CFG0 = "I1_CFG = {'tau': 0.6, 'min_peaks': 6, 'lib_conf': 0.825, 'ppm': 10.0, 'rank': 3, 'max_per_molecule': 2}"
if (args.rank, args.maxper) != (3, 2):   # D-2026-11-30-08: placement variants; only the rank / max_per_molecule values change
    cell_src = raw_cell.decode('utf-8')
    assert cell_src.count(CFG0) == 1
    cell_src = cell_src.replace(CFG0, CFG0.replace("'rank': 3", f"'rank': {args.rank}").replace("'max_per_molecule': 2", f"'max_per_molecule': {args.maxper}"))
    ns = {}
    exec(compile(cell_src[:cell_src.index('def _i1_chem')], 'i1_head', 'exec'), ns)
    assert ns['I1_CFG'] == {'tau': 0.6, 'min_peaks': 6, 'lib_conf': 0.825, 'ppm': 10.0, 'rank': args.rank,
                            'max_per_molecule': args.maxper}
    raw_cell = cell_src.encode('utf-8')
    CELL_SHA = hashlib.sha256(raw_cell).hexdigest()
    print('placement rank', args.rank, 'max', args.maxper, '; modified cell sha256', CELL_SHA)
blob = base64.b64encode(zlib.compress(raw_cell, 9)).decode('ascii')
assert zlib.decompress(base64.b64decode(blob)) == raw_cell

SRC = HERE / args.src
raw = (SRC / f'{SRC.name}.ipynb').read_bytes()
sha = hashlib.sha256(raw).hexdigest()
assert sha.startswith(SRC_SHA[args.src]), (args.src, sha)
print('source', SRC.name, 'notebook sha256', sha)
nb = json.loads(raw.decode('utf-8'))
last = ''.join(nb['cells'][-1]['source'])
assert nb['cells'][-1]['cell_type'] == 'code' and last.startswith(G2M_HEAD), 'the g2m cell must be the last cell'
assert 'Linked-neighbour' not in json.dumps(nb), 'source already has i1'

wrapper = (
    "# ---- linked-neighbour analogues (i1): last cell of mathleteutd/casmi26-virtual-nps-neighbour-analogues (Apache 2.0),\n"
    + ("# its 16 edits -> the tier's 46 derive.py transforms (ours, D-2026-11-30-05); nothing else changed.\n"
       if args.edits == 'derive' else "# unchanged.\n") +
    (f"# placement (ours, {args.did}): rank {args.rank}, at most {args.maxper} per molecule (public cell: rank 3, at most 2).\n"
     if (args.rank, args.maxper) != (3, 2) else '') +
    "# zlib+base64 (1 MiB limit), sha256-checked, run in the notebook globals (ROOT, IS_RERUN) as in the public notebook.\n"
    "import base64 as _i1b, hashlib as _i1h, zlib as _i1z\n"
    f"_I1W = _i1z.decompress(_i1b.b64decode('{blob}')).decode('utf-8')\n"
    f"assert _i1h.sha256(_I1W.encode('utf-8')).hexdigest() == '{CELL_SHA}', 'i1 cell changed'\n"
    "exec(compile(_I1W, 'i1_cell', 'exec'), globals())\n")
compile(wrapper, 'i1_wrapper', 'exec')
_wns = {}                                   # the wrapper's own lines run here (exec of the cell itself replaced by a stub)
exec(compile(wrapper.replace("exec(compile(_I1W, 'i1_cell', 'exec'), globals())", "pass"), 'i1_wrapper', 'exec'), _wns)
assert _wns['_I1W'].encode('utf-8') == raw_cell
nb['cells'].append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
                    'source': wrapper.splitlines(keepends=True)})

nb0 = json.loads(raw.decode('utf-8'))
assert len(nb['cells']) == len(nb0['cells']) + 1
for j, (a, b) in enumerate(zip(nb0['cells'], nb['cells'])):
    assert a == b, j
if args.trim_meta:   # notebook-level metadata no cell reads: provenance record, papermill run record, stale Kaggle UI block
    for k in ('casmi', 'papermill', 'kaggle'):
        nb['metadata'].pop(k, None)
    assert set(nb['metadata']) <= {'kernelspec', 'language_info'}, sorted(nb['metadata'])


def cli_size(n):
    """What the Kaggle CLI uploads (kernels_push: code outputs cleared, sources joined, json.dumps ASCII-escaped)."""
    n = json.loads(json.dumps(n))
    for c in n['cells']:
        if c['cell_type'] == 'code' and 'outputs' in c:
            c['outputs'] = []
        if isinstance(c.get('source'), list):
            c['source'] = ''.join(c['source'])
    return len(json.dumps(n))


DST = HERE / args.slug
if DST.exists():
    shutil.rmtree(DST)
DST.mkdir()
txt = json.dumps(nb, ensure_ascii=False, separators=(',', ':'))
(DST / f'{args.slug}.ipynb').write_bytes((txt + chr(10)).encode('utf-8'))
meta = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
meta['id'] = f'{args.owner}/{args.slug}'
meta['title'] = args.slug.replace('-', ' ')
meta['code_file'] = f'{args.slug}.ipynb'
(DST / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
msg0 = (SRC / 'message.txt').read_text(encoding='utf-8').strip()
src_child = {'enveda-exp002-c136-ps-v509-genmf-rank3': 'child-136', 'enveda-exp002-c137-ps-ownq': 'child-137',
             'enveda-exp002-c138-ps512-genmf-rank3': 'child-138'}[args.src]
etxt = ('with the virtual tier\'s 46 derive.py transforms as its edit table' if args.edits == 'derive' else 'unchanged')
if (args.rank, args.maxper) != (3, 2):
    etxt += f', inserts at rank {args.rank} (at most {args.maxper} per molecule) instead of rank 3 (at most 2)'
msg = (f'exp002 child-{args.child} = {src_child} + the public linked-neighbour analogue cell (mathleteutd, i1: edits of a '
       f'library-confident spectral neighbour\'s answer at rank 3, max 2, ranks 1-2 unchanged) appended last, {etxt} '
       f'({args.did}); {msg0[len("exp002 "):] if msg0.startswith("exp002 ") else msg0}')
(DST / 'message.txt').write_text(msg + '\n', encoding='utf-8')
size = (DST / f'{args.slug}.ipynb').stat().st_size
print('written', DST, size, 'bytes; sha256', hashlib.sha256((DST / f'{args.slug}.ipynb').read_bytes()).hexdigest())
print('message:', msg[:300])
cs = cli_size(nb)
print('CLI upload size', cs, '(limit', LIMIT, ')')
assert cs < LIMIT, 'CLI upload over the 1 MiB push limit (400 Bad Request at SaveKernel)'
