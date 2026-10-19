"""Package the fixed timsTOF class-3 contract without touching armed HOLD244 kernels."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'EXP/EXP002/harness'))
import codex_tims_contract as T
import build_class3_kernel as C

POPULATION = 'HOLD-250-tims; NPX/HOLD244-disjoint'


def assignment(source, name, value):
    nodes = [n for n in ast.parse(source).body if isinstance(n, ast.Assign)
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
    if len(nodes) != 1:
        raise ValueError('Missing unique assignment: ' + name)
    n = nodes[0]
    lines = source.splitlines(keepends=True)
    lines[n.lineno - 1:n.end_lineno] = [f'{name} = {value!r}\n']
    return ''.join(lines)


def contract():
    dest = ROOT / 'reports/val/codex_class3_tims_contract'
    audit = json.loads((dest / 'audit.json').read_text())
    if audit['status'] != 'PREPARED_NOT_INFERRED' or audit['query']['molecules'] != 250:
        raise ValueError('TimsTOF contract is not complete')
    if audit['official_overlap_npx'] or audit['official_overlap_hold244'] or audit['train']['equivalent_rows_remaining']:
        raise ValueError('TimsTOF contract failed purge/disjointness')
    for name, expected in audit['files_sha256'].items():
        if Path(name).name != name or T.sha(dest / name) != expected:
            raise ValueError('TimsTOF contract file drift')
    for path, expected in audit['frozen_sha256'].items():
        if T.sha(path) != expected:
            raise ValueError('Frozen split drift')
    for path, expected in ((C.C3.__file__, audit['class3_validation_sha256']),
                           (C.NV.__file__, audit['npx_validation_sha256']),
                           (ROOT / 'external/ds_foldsafe/split.parquet', audit['fpnet_split_sha256'])):
        if T.sha(path) != expected:
            raise ValueError('Validation source/split drift')
    cohort = json.loads((dest / 'cohort.json').read_text())
    expect = json.loads((dest / 'expect.json').read_text())
    return cohort, expect, dict(audit, cohort_labels_sha256=T.sha(dest / 'val_labels.csv'))


def transform(nb, cohort, expect, smoke, audit, datasets):
    before = C.B.segments(nb)
    provenance = C.transform(nb, cohort, expect, smoke, audit, datasets)
    cell = next(c for c in C.B.code_cells(nb) if 'NPX_MASK, NPX_SMOKE = ' in ''.join(c['source']))
    source = ''.join(cell['source'])
    constants = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(source).body
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                 and n.targets[0].id in {'NPX_CODE_BLOBS', 'NPX_BUILD'}}
    module = Path(C.C3.__file__).read_text(encoding='utf-8').replace('HOLD-244, disjoint from organizer NPX', POPULATION)
    constants['NPX_CODE_BLOBS']['class3_validation.py'] = C.NV.blob(module)
    provenance.update(population=POPULATION, kernel='rafiurrahman01/enveda-exp002-codex-class3-tims',
                      class3_module_sha256=hashlib.sha256(module.encode()).hexdigest(),
                      tims_contract_query_sha256=audit['files_sha256']['class3_queries.parquet'])
    source = assignment(source, 'NPX_CODE_BLOBS', constants['NPX_CODE_BLOBS'])
    source = assignment(source, 'NPX_BUILD', provenance)
    cell['source'] = [source]
    nb['cells'][0]['source'] = ['**Fixed 250-identity timsTOF class-3 diagnostic. Never submit.** '
                                'NPX/HOLD244-disjoint; previously exposed E1/adduct population.']
    if C.B.segments(nb) != before:
        raise ValueError('Ranking cells changed')
    for i, code in enumerate(C.B.code_cells(nb)):
        compile(''.join(code['source']), f'tims_cell_{i}', 'exec')
    return provenance


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--gencfg', choices=['D'])
    ap.add_argument('--dataset-lock', type=Path)
    args = ap.parse_args()
    cohort, expect, audit = contract()
    if args.gencfg:
        selected = json.loads((ROOT / 'reports/val/gen_select.json').read_text())
        if selected['gpu_tag'] != 'genD':
            raise ValueError('Config D is not the independent NPX selection')
    with tempfile.TemporaryDirectory() as temp:
        C.B.KDIR = Path(temp)
        base = C.B.build('dbdrop', smoke=not args.full, bio='ccby', gencfg=args.gencfg)
        meta = json.loads((base / 'kernel-metadata.json').read_text())
        if args.dataset_lock:
            locked = json.loads(args.dataset_lock.read_text())['dataset_sources']
            if {s.rsplit('/', 1)[0] for s in locked} != set(meta['dataset_sources']) or any(
                    len(s.split('/')) != 3 or not s.split('/')[-1].isdigit() for s in locked):
                raise ValueError('Dataset lock does not exactly cover package sources')
            meta['dataset_sources'] = locked
        nb = json.loads((base / meta['code_file']).read_text())
        provenance = transform(nb, cohort, expect, not args.full, audit, meta['dataset_sources'])
        suffix = ('full' if args.full else 'smoke') + ('-gend' if args.gencfg else '')
        slug = 'enveda-exp002-codex-class3-tims-' + suffix
        dest = ROOT / 'EXP/EXP002/kernels' / ('codex_class3_tims_' + suffix.replace('-', '_'))
        dest.mkdir(parents=True, exist_ok=True)
        meta.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb')
        (dest / meta['code_file']).write_text(json.dumps(nb, indent=1), encoding='utf-8')
        C.NV.dump_json(dest / 'kernel-metadata.json', meta)
        C.NV.dump_json(dest / 'build_provenance.json', dict(provenance, status='BUILT_NOT_PUSHED',
                      smoke=not args.full, actual_kernel=meta['id'], ranking_cells_unchanged=True,
                      notebook_sha256=T.sha(dest / meta['code_file'])))
    contract()  # Check frozen/provenance again after packaging.
    print('BUILT_NOT_PUSHED', dest, flush=True)


if __name__ == '__main__':
    main()
