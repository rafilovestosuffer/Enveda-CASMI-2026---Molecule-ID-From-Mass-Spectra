"""Build the fixed obscure in-pool panel requested by Claude; never push or queue."""
import argparse
import ast
import json
from pathlib import Path
import tempfile

import build_codex_tims_kernel as T
import codex_tims_inpool as I


def transform(nb, cohort, expect, audit, datasets):
    B, NV = T.C.B, T.C.NV
    before = B.segments(nb)
    cell = next(c for c in B.code_cells(nb) if 'NPX_MASK, NPX_SMOKE = ' in ''.join(c['source']))
    source = ''.join(cell['source'])
    constants = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(source).body
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
                 and n.targets[0].id in {'NPX_CODE_BLOBS', 'NPX_BUILD'}}
    blobs, provenance = constants['NPX_CODE_BLOBS'], constants['NPX_BUILD']
    blobs['class3_validation.py'] = NV.blob(Path(T.C.C3.__file__).read_text(encoding='utf-8'))
    blobs['codex_tims_inpool.py'] = NV.blob(Path(I.__file__).read_text(encoding='utf-8'))
    provenance.update(population=T.POPULATION, dataset_sources=sorted(datasets),
                      cohort_labels_sha256=audit['cohort_labels_sha256'],
                      tims_contract_query_sha256=audit['files_sha256']['class3_queries.parquet'],
                      fpnet_split_sha256=audit['fpnet_split_sha256'],
                      tims_inpool_module_sha256=T.T.sha(I.__file__))
    source = T.assignment(source, 'NPX_BUILD', provenance)
    source = T.assignment(source, 'NPX_CODE_BLOBS', blobs)
    n = expect['train_rows_dropped']['dbdrop']
    source = T.assignment(source, 'NPX_EXPECT', dict(manifest_sha256=expect['manifest_sha256'],
                                                   train_rows_dropped={'nospec': n, 'nospece2': n}))
    source = B.replace_once(source, '    import npx_nospece2 as N2\n',
                           '    import npx_nospece2 as N2\n    import class3_validation as C3\n'
                           '    import codex_tims_inpool as T2\n')
    source = B.replace_once(source, 'NPX.build_queries(_train, NPX.SMOKE_N if NPX_SMOKE else 0)',
                           f'C3.build_queries(_train, {cohort!r}, NPX.SMOKE_N if NPX_SMOKE else 0)')
    source = B.replace_once(source, "_split.loc[_split.fold == 'np', 'inchikey14']",
                           "_split.loc[_split.fold == 'hold', 'inchikey14']")
    source = B.replace_once(source, 'N2.setup(train_path=_train,',
                           "T2.setup(pool_meta_path=os.path.join(POOL_DIR, 'pool_meta.parquet'), train_path=_train,")
    source = B.replace_once(source, 'NPX_ON = not IS_RERUN',
                           "assert not IS_RERUN, 'tims in-pool diagnostic cannot be submitted'\nNPX_ON = True")
    source = B.replace_once(source, '    COMP = NPX_COMP\n',
                           "    _test.to_parquet(os.path.join(NPX_STAGE, 'class3_queries.parquet'), index=False)\n"
                           "    NPX_BUILD['class3_queries_sha256'] = NPX.sha256_bytes(open(os.path.join(NPX_STAGE, 'class3_queries.parquet'), 'rb').read())\n"
                           '    COMP = NPX_COMP\n')
    cell['source'] = [source]
    B.apply_patch(nb, '    NPX_RESULT, NPX_PARITY, NPX_HEALTH = N2.finalize(\n',
                  '    NPX_RESULT, NPX_PARITY, NPX_HEALTH = T2.finalize(\n')
    nb['cells'][0]['source'] = ['**Obscure in-pool timsTOF diagnostic, 250 fixed identities. Never submit.**']
    if B.segments(nb) != before:
        raise ValueError('Ranking cells changed')
    for i, c in enumerate(B.code_cells(nb)):
        compile(''.join(c['source']), f'tims_inpool_{i}', 'exec')
    return provenance


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full', action='store_true')
    args = ap.parse_args()
    cohort, expect, audit = T.contract()
    with tempfile.TemporaryDirectory() as tmp:
        T.C.B.KDIR = Path(tmp)
        folder = T.C.B.build('nospece2', smoke=not args.full, bio='ccby')
        meta = json.loads((folder / 'kernel-metadata.json').read_text())
        nb = json.loads((folder / meta['code_file']).read_text())
        provenance = transform(nb, cohort, expect, audit, meta['dataset_sources'])
        suffix = 'full' if args.full else 'smoke'
        slug = 'enveda-exp002-codex-tims-inpool-' + suffix
        dest = T.ROOT / 'EXP/EXP002/kernels' / ('codex_tims_inpool_' + suffix)
        dest.mkdir(parents=True, exist_ok=True)
        meta.update(id='rafiurrahman01/' + slug, title=slug.replace('-', ' '), code_file=slug + '.ipynb')
        (dest / meta['code_file']).write_text(json.dumps(nb, indent=1), encoding='utf-8')
        T.C.NV.dump_json(dest / 'kernel-metadata.json', meta)
        T.C.NV.dump_json(dest / 'build_provenance.json', dict(provenance, status='BUILT_NOT_PUSHED',
                      smoke=not args.full, notebook_sha256=T.T.sha(dest / meta['code_file'])))
    print('BUILT_NOT_PUSHED', dest, flush=True)


if __name__ == '__main__':
    main()
