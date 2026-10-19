"""Build isolated second-population class-3 validation; never pushes or changes existing kernels.

Usage: python EXP/EXP002/patches/build_class3_kernel.py [--full] [--reuse-contract] [--gencfg B]
Local preparation is bounded by the repository's 30-minute iteration limit.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'EXP/EXP002/harness'))
import class3_validation as C3
import npx_validation as NV
import build_npx_kernel as B


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_contract(dest):
    """Reject mismatched cached cohort/manifest/counts without rereading the full train."""
    cohort, expect, audit = [json.loads((dest / f'{n}.json').read_text()) for n in ('cohort', 'expect', 'audit')]
    manifest = pd.read_parquet(dest / 'query_manifest.parquet')
    labels = pd.read_csv(dest / 'val_labels.csv')
    if (len(labels) != 244 or labels.metric_key.nunique() != 244 or labels.molecule_id.nunique() != 244
            or set(labels.metric_key) != set(cohort['official_keys'])
            or set(manifest.metric_key) != set(labels.metric_key)
            or set(manifest.inchikey14) - set(cohort['stored_keys'])):
        raise ValueError('Cached class-3 cohort identities disagree')
    if NV.manifest_digest(manifest) != expect['manifest_sha256'] or expect['manifest_sha256'] != audit['query']['manifest_sha256']:
        raise ValueError('Cached query manifest changed')
    if (len(manifest) != audit['query']['spectra'] or audit['query']['molecules'] != 244
            or expect['train_rows_dropped']['dbdrop'] != audit['train']['rows_dropped']
            or audit['train']['equivalent_rows_remaining'] != 0 or audit['official_overlap_npx'] != 0):
        raise ValueError('Cached class-3 audit disagrees')
    if audit['cohort_labels_sha256'] != sha(ROOT / 'reports/val/enveda-exp002-val-fold0np-nospec-fs-e1/stage_cache/val_labels.csv'):
        raise ValueError('Source cohort changed')
    if audit['fpnet_split_sha256'] != sha(ROOT / 'external/ds_foldsafe/split.parquet'):
        raise ValueError('Fold-safe split changed')
    return cohort, expect, audit


def prepare():
    print('class3 prepare: verifying fixed cohort identities', flush=True)
    labels_path = ROOT / 'reports/val/enveda-exp002-val-fold0np-nospec-fs-e1/stage_cache/val_labels.csv'
    lab = pd.read_csv(labels_path)
    split = pd.read_parquet(ROOT / 'external/ds_foldsafe/split.parquet')
    if not set(lab.inchikey14) <= set(split.loc[split.fold == 'hold', 'inchikey14']):
        raise ValueError('Cohort is not fully in the withheld HOLD fold')
    dest = ROOT / 'reports/val/codex_class3_contract'
    dest.mkdir(parents=True, exist_ok=True)
    npx_path = ROOT / 'reports/val/npx_contract/val_labels.csv'
    cache_path = dest / 'cohort_identity_cache.json'
    fingerprint = {'labels': sha(labels_path), 'npx': sha(npx_path), 'metric_code': sha(NV.__file__)}
    cached = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    if cached.get('fingerprint') == fingerprint:
        keys, npx_keys = set(cached['keys']), set(cached['npx_keys'])
    else:
        keys = set(C3.metric_keys(lab.smiles).values())
        npx = pd.read_csv(npx_path)
        npx_keys = set(C3.metric_keys(npx.smiles).values())
        if None not in keys and None not in npx_keys:
            NV.dump_json(cache_path, dict(fingerprint=fingerprint, keys=sorted(keys), npx_keys=sorted(npx_keys)))
    if None in keys or len(keys) != 244 or keys & npx_keys:
        raise ValueError('Expected 244 distinct official identities disjoint from NPX')
    cohort = dict(stored_keys=sorted(set(lab.inchikey14)), official_keys=sorted(keys))
    train = ROOT / 'data/raw/train.parquet'
    print('class3 prepare: selecting query spectra', flush=True)
    man, labels, _, _, smiles, info = C3.build_queries(train, cohort)
    truth = NV.TruthSets.from_smiles(smiles)
    print('class3 prepare: auditing train purge, four workers', flush=True)
    _, stats = C3.train_drop_mask(train, 'dbdrop', truth, workers=4)
    expect = dict(manifest_sha256=info['manifest_sha256'], train_rows_dropped={'dbdrop': stats['rows_dropped']})
    audit = dict(query=info, train=stats, cohort_labels_sha256=sha(labels_path), official_overlap_npx=0,
                 fpnet_split_sha256=sha(ROOT / 'external/ds_foldsafe/split.parquet'), status='PREPARED_NOT_RUN')
    dest = ROOT / 'reports/val/codex_class3_contract'
    dest.mkdir(parents=True, exist_ok=True)
    man.to_parquet(dest / 'query_manifest.parquet', index=False)
    labels.to_csv(dest / 'val_labels.csv', index=False)
    NV.dump_json(dest / 'audit.json', audit)
    NV.dump_json(dest / 'cohort.json', cohort)
    NV.dump_json(dest / 'expect.json', expect)
    print(json.dumps(audit, default=int), flush=True)
    return cohort, expect, audit


def transform(nb, cohort, expect, smoke, audit, dataset_sources=()):
    # Rebuild only the validation setup cell; retain all dbdrop runtime patches and ranking cells.
    hits = [c for c in B.code_cells(nb) if 'NPX_MASK, NPX_SMOKE = ' in ''.join(c['source'])]
    if len(hits) != 1:
        raise ValueError('Missing validation setup cell')
    source = ''.join(hits[0]['source'])
    import ast
    values = {}
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ('NPX_CODE_BLOBS', 'NPX_BUILD'):
                values[name] = ast.literal_eval(node.value)
    blobs = values['NPX_CODE_BLOBS']
    module = Path(C3.__file__).read_text(encoding='utf-8')
    blobs['class3_validation.py'] = NV.blob(module)
    build = dict(values['NPX_BUILD'], kernel='rafiurrahman01/enveda-exp002-codex-class3-hold',
                 class3_module_sha256=hashlib.sha256(module.encode()).hexdigest(),
                 cohort_labels_sha256=audit['cohort_labels_sha256'], population='HOLD-244; NPX-disjoint',
                 class3_contract_sha256=hashlib.sha256(json.dumps(dict(cohort=cohort, expect=expect), sort_keys=True).encode()).hexdigest(),
                 fpnet_split_sha256=audit.get('fpnet_split_sha256'), dataset_sources=sorted(dataset_sources))
    val = (B.VAL_CELL.replace('__MASK__', repr('dbdrop')).replace('__SMOKE__', repr(smoke))
           .replace('__EXPECT__', repr(expect)).replace('__BLOBS__', repr(blobs)).replace('__BUILD__', repr(build)))
    val = B.replace_once(val, '    import npx_validation as NPX\n',
                         '    import npx_validation as NPX\n    import class3_validation as C3\n')
    val = B.replace_once(val, 'NPX.build_queries(_train, NPX.SMOKE_N if NPX_SMOKE else 0)',
                         f'C3.build_queries(_train, {cohort!r}, NPX.SMOKE_N if NPX_SMOKE else 0)')
    val = B.replace_once(val, "    assert _info['manifest_sha256'] == NPX_EXPECT['manifest_sha256']",
                         "    print('class3 query contract pandas', pd.__version__, 'null instruments', "
                         "int(_man.instrument_type.isna().sum()), 'digest', _info['manifest_sha256'], flush=True)\n"
                         "    assert _info['manifest_sha256'] == NPX_EXPECT['manifest_sha256']")
    val = B.replace_once(val, "_split.loc[_split.fold == 'np', 'inchikey14']", "_split.loc[_split.fold == 'hold', 'inchikey14']")
    val = B.replace_once(val, 'NPX.train_drop_mask(_train, NPX_MASK, NPX_TRUTH, workers=4)',
                         'C3.train_drop_mask(_train, NPX_MASK, NPX_TRUTH, workers=4)')
    val = B.replace_once(val, "        NPX_TRUTH.to_json('/tmp/npx_truth.json')\n",
                         "        NPX_TRUTH.to_json('/tmp/npx_truth.json')\n"
                         "        os.environ['CLASS3_TRUTH_JSON'] = '/tmp/npx_truth.json'\n")
    val = B.replace_once(val, '    COMP = NPX_COMP\n',
                         "    _test.to_parquet(os.path.join(NPX_STAGE, 'class3_queries.parquet'), index=False)\n"
                         "    NPX_BUILD['class3_queries_sha256'] = NPX.sha256_bytes(open(os.path.join(NPX_STAGE, 'class3_queries.parquet'), 'rb').read())\n"
                         '    COMP = NPX_COMP\n')
    # Validation kernels must never score hidden test rows, even if accidentally selected for submission.
    val = B.replace_once(val, 'NPX_ON = not IS_RERUN',
                         "assert not IS_RERUN, 'class3 diagnostic kernel cannot be submitted'\nNPX_ON = True")
    hits[0]['source'] = [val]
    B.apply_patch(nb, "open('/kaggle/working/probe_core2.py', 'w').write(CORE + V17_PATCH)",
                  "open('/kaggle/working/probe_core2.py', 'w').write(C3.patch_pc_core(CORE + V17_PATCH))")
    B.apply_patch(nb, 'NPX_RESULT, NPX_PARITY, NPX_HEALTH = NPX.finalize(',
                  'NPX_RESULT, NPX_PARITY, NPX_HEALTH = C3.finalize(')
    nb['cells'][0]['source'] = ['**Class-3 diagnostic: fixed HOLD-244 population, disjoint from NPX.** '
                                'All truth-equivalent database entries are removed before inference; generated '
                                'candidates remain legal. Some model channels remain exposed. Never submit this kernel.']
    return build


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--reuse-contract', action='store_true', help='Use a previously prepared contract with verified file hashes')
    ap.add_argument('--gencfg', choices=sorted(B.GENCFGS), help='One config selected independently on NPX; no HOLD sweep')
    args = ap.parse_args()
    frozen = {str(p): sha(p) for p in (ROOT / 'splits/FROZEN', ROOT / 'splits/cv_v1.json')}
    if args.reuse_contract:
        d = ROOT / 'reports/val/codex_class3_contract'
        cohort, expect, audit = load_contract(d)
    else:
        cohort, expect, audit = prepare()
    with tempfile.TemporaryDirectory() as tmp:
        B.KDIR = Path(tmp)  # process-local override; existing NPX/Claude kernel folders are never touched
        base = B.build('dbdrop', smoke=not args.full, bio='ccby', gencfg=args.gencfg)
        meta = json.loads((base / 'kernel-metadata.json').read_text())
        nb = json.loads((base / meta['code_file']).read_text())
        cells_before = B.segments(nb)
        provenance = transform(nb, cohort, expect, not args.full, audit, meta['dataset_sources'])
        assert B.segments(nb) == cells_before, 'Ranking cells changed'
        for i, c in enumerate(B.code_cells(nb)):
            compile(''.join(c['source']), f'class3_cell_{i}', 'exec')
        # Execute just constant assignments from the PC source cell, never kernel inference.
        import ast
        pc_cell = next(''.join(c['source']) for c in B.code_cells(nb) if 'C3.patch_pc_core(CORE + V17_PATCH)' in ''.join(c['source']))
        constants = {}
        for node in ast.parse(pc_cell).body:
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ('CORE', 'V17_PATCH'):
                constants[node.targets[0].id] = ast.literal_eval(node.value)
        C3.patch_pc_core(constants['CORE'] + constants['V17_PATCH'])
        suffix = ('-full' if args.full else '-smoke') + (f'-gen{args.gencfg.lower()}' if args.gencfg else '')
        slug = 'enveda-exp002-codex-class3-hold' + suffix
        out = ROOT / 'EXP/EXP002/kernels' / ('codex_class3_hold' + suffix.replace('-', '_'))
        out.mkdir(parents=True, exist_ok=True)
        meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
        (out / meta['code_file']).write_text(json.dumps(nb, indent=1), encoding='utf-8')
        NV.dump_json(out / 'kernel-metadata.json', meta)
        NV.dump_json(out / 'build_provenance.json', dict(provenance, actual_kernel=meta['id'], smoke=not args.full,
                     status='BUILT_NOT_PUSHED', ranking_cells_unchanged=True, notebook_sha256=sha(out / meta['code_file'])))
    assert all(sha(p) == h for p, h in frozen.items()), 'Frozen split changed'
    print('BUILT_NOT_PUSHED', out, flush=True)


if __name__ == '__main__':
    main()
