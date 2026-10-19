"""Class-3 validation on a fixed second cohort. Never alters the frozen training split.

Database identities are removed before inference. Generated structures remain legal.
Only aggregate diagnostics are printed; the private cohort stays in the kernel package.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

import npx_validation as NV

ADDUCTS = {'[M+H]+', '[M-H]-', '[M+Na]+', '[M+NH4]+', '[M+K]+', '[M+Cl]-', '[M+CH2O2-H]-', '[M-H2O+H]+'}


def metric_keys(smiles):
    unique = list(dict.fromkeys(smiles))
    if len(unique) < 32:
        values = [NV.canonicalize_smiles_to_ik14(s) for s in unique]
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=4) as pool:
            values = list(pool.map(NV.canonicalize_smiles_to_ik14, unique, chunksize=8))
    return dict(zip(unique, values))


def build_queries(train_path, cohort, smoke_n=0):
    import pyarrow.dataset as ds
    q = ds.dataset(train_path, format='parquet').scanner(
        columns=NV.QUERY_COLS, filter=ds.field('inchikey14').isin(cohort['stored_keys']),
        use_threads=False, batch_size=2048, batch_readahead=1, fragment_readahead=1).to_table().to_pandas()
    # First choose one instrument/source per identity, then cap at six spectra in stable file order.
    # Do not select by model score, generated-candidate recall, or the eventual ranking result.
    # Canonicalize structures once, not once per collision energy / library spectrum.
    print('class3 queries: rows', len(q), 'unique structures', q.normalized_smiles.nunique(), flush=True)
    key_map = metric_keys(q.normalized_smiles.dropna().unique())
    q['metric_key'] = q.normalized_smiles.map(key_map)
    missing_before_adduct_filter = len(set(cohort['official_keys']) - set(q.metric_key))
    q = q[q.metric_key.isin(cohort['official_keys']) & q.adduct.isin(ADDUCTS)].copy()
    q['_ordinal'] = np.arange(len(q))
    groups = []
    for key, g in q.groupby('metric_key', sort=True):
        tims = g.instrument_type.astype(str).str.lower().str.contains('timstof', regex=False)
        preferred = g[(g.ingest_lib == 'enveda-180') & tims]
        if not len(preferred):
            preferred = g[tims]
        if not len(preferred):
            preferred = g
        source = preferred.ingest_lib.value_counts().sort_index().idxmax()
        groups.append(preferred[preferred.ingest_lib == source].sort_values('_ordinal').head(6))
    if not groups:
        raise ValueError('No eligible class-3 queries')
    q = pd.concat(groups, ignore_index=True)
    if set(q.metric_key) != set(cohort['official_keys']):
        raise ValueError('Class-3 cohort missing identities: before adduct filter=' + str(missing_before_adduct_filter)
                         + ', after=' + str(len(set(cohort['official_keys']) - set(q.metric_key))))
    mapping = {k: f'c3hold_{i:04d}' for i, k in enumerate(sorted(q.metric_key.unique()))}
    q['molecule_id'] = q.metric_key.map(mapping)
    q['np_source_row'] = np.arange(len(q))  # field name retained for shared manifest hashing only
    man = q[['np_source_row', 'molecule_id', 'inchikey14', 'metric_key', 'adduct', 'instrument_type']]
    labels_all = q.drop_duplicates('metric_key')[['molecule_id', 'normalized_smiles', 'inchikey14', 'metric_key']]
    labels_all = labels_all.rename(columns={'normalized_smiles': 'smiles'}).reset_index(drop=True)
    query_smiles = sorted(q.normalized_smiles.unique())
    info = dict(population='fixed HOLD fold, disjoint from organizer NPX', molecules=len(labels_all), spectra=len(q),
                manifest_sha256=NV.manifest_digest(man), instruments=q.instrument_type.value_counts().to_dict(),
                official_keys=q.metric_key.nunique(), source_rule='prefer enveda-180 timsTOF, then timsTOF, then largest source; first six')
    labels = labels_all
    if smoke_n:
        keep = sorted(labels_all.molecule_id)[:smoke_n]
        labels = labels_all[labels_all.molecule_id.isin(keep)].reset_index(drop=True)
        q = q[q.molecule_id.isin(keep)]
    test = q.assign(spectrum_id=[f'c3s_{r:05d}' for r in q.np_source_row])[NV.TEST_COLS].reset_index(drop=True)
    info.update(query_molecules=len(labels), query_spectra=len(test))
    return man, labels_all, labels, test, query_smiles, info


def train_drop_mask(train_path, mask, truth, workers=1):
    """Remove only equivalents of the fixed cohort; unrelated NPX reference rows stay intact."""
    import pyarrow.parquet as pq
    if mask != 'dbdrop':
        raise ValueError('class-3 requires dbdrop')
    t = pq.read_table(train_path, columns=['normalized_smiles']).to_pandas()
    unique = pd.unique(t.normalized_smiles.dropna())
    hit = set(unique[truth.match_array(unique, workers)])
    drop = t.normalized_smiles.isin(hit).to_numpy()
    return drop, dict(mask='class3', rows=len(t), rows_dropped=int(drop.sum()), equivalent_smiles=len(hit),
                      match=dict(truth.last_stats), equivalent_rows_remaining=int((t.normalized_smiles.isin(hit) & ~drop).sum()))


PC_ANCHOR = '    for i, s in enumerate(smis):\n        m = Chem.MolFromSmiles(s)\n'
PC_INSERT = '''    for i, s in enumerate(smis):
        if _class3_blocked(s):
            diag['class3_dropped_before_fingerprint'] = diag.get('class3_dropped_before_fingerprint', 0) + 1
            continue
        m = Chem.MolFromSmiles(s)
'''
PC_HELPER = '''
# Class-3 mask: preserve original window row offsets for aligned popularity arrays.
_CLASS3_TRUTH = None
_CLASS3_MEMO = {}
def _class3_blocked(smiles):
    global _CLASS3_TRUTH
    path = os.environ.get('CLASS3_TRUTH_JSON')
    if not path:
        return False
    if _CLASS3_TRUTH is None:
        import sys
        sys.path.insert(0, os.environ['NPX_CODE'])
        import npx_validation as _class3_nv
        _CLASS3_TRUTH = _class3_nv.TruthSets.from_json(path)
    if smiles not in _CLASS3_MEMO:
        _CLASS3_MEMO[smiles] = _CLASS3_TRUTH.matches(smiles)
    return _CLASS3_MEMO[smiles]
'''


def patch_pc_core(source):
    """Mask before first-stage shortlist and normalization, not after output truncation.

    CORE + V17_PATCH has two branches (plain/popularity). Allow the vendor S1 third
    branch for tests, but reject drift rather than silently missing a scoring branch.
    """
    count = source.count(PC_ANCHOR)
    if count not in (2, 3) or '_class3_blocked' in source:
        raise ValueError(f'Class-3 PC patch expected 2 or 3 fresh score loops, found {count}')
    patched = source.replace(PC_ANCHOR, PC_INSERT) + PC_HELPER
    compile(patched, 'class3_probe_core', 'exec')
    return patched


def database_route_violations(stage_data, metric_map, official_truth):
    """Check every retained database candidate against the entire purged cohort.

    Do not stop at the first truth occurrence: a generated alias must not hide a
    leaked pool alias later in the list. Generated candidates remain permitted.
    """
    counts = dict(base_pool=0, engine2=0, pubchem=0, dreams_tail=0, missing_metric_keys=0, malformed_base=0)
    def check(route, smiles):
        for s in smiles:
            if s not in metric_map:
                counts['missing_metric_keys'] += 1
            elif metric_map[s] in official_truth:
                counts[route] += 1
    for value in stage_data['base'].values():
        if len(value) < 5 or len(value[0]) != len(value[4]):
            counts['malformed_base'] += 1
            continue
        check('base_pool', [s for s, form in zip(value[0], value[4]) if not str(form).endswith('|gen')])
    for value in stage_data['eng'].values():
        check('engine2', value.get('smiles') or [])
    for value in stage_data['pc'].values():
        check('pubchem', value.get('pc') or [])
    for value in stage_data['dreams'].values():
        check('dreams_tail', value)
    return counts


def finalize(**kw):
    result, parity, health = NV.finalize(**kw)
    stage = Path(kw['out_dir']) / 'stage_cache'
    load = lambda name: json.loads((stage / f'{name}.json').read_text())
    violations = database_route_violations({name: load(name) for name in ('base', 'eng', 'pc', 'dreams')},
                                         load('metric_key'), kw['truth'].official)
    pc_violations = int(result['channel_truth_presence'].get('pubchem', 0))
    ok = bool(result['healthy'] and pc_violations == 0 and not any(violations.values())
              and os.environ.get('CLASS3_TRUTH_JSON'))
    result.update(mask='class3', population='fixed HOLD fold, disjoint from NPX', healthy=ok,
                  qualification='In-kernel database-absent diagnostic on a second population. Some pretrained channels '
                                'remain exposed; this is not evidence of fully unseen molecular generalization.')
    health.update(healthy=ok, class3_pubchem_truth_violations=pc_violations,
                  class3_database_violations=violations, class3_mask_active=bool(os.environ.get('CLASS3_TRUTH_JSON')))
    NV.dump_json(Path(kw['summary_dir']) / 'npx_result.json', result)
    NV.dump_json(Path(kw['summary_dir']) / 'channel_health.json', health)
    exposure = [dict(row, validation_population='HOLD-244, disjoint from organizer NPX') for row in NV.EXPOSURE]
    for row in exposure:
        if row['status'] == 'fold-safe':
            row['note'] = 'All query stored identities are asserted in the existing withheld HOLD fold of fpnet_fold0.'
        elif row['channel'] == 'GLACIER-E1':
            row['note'] = 'Production E1 retained. Base-checkpoint exposure remains possible; no unseen-model certification.'
        elif row['channel'] == 'engine-1 pool training-structure tables':
            row['note'] = 'Class-3 removes every query-equivalent pool row from all candidate and generation-known-key windows.'
    NV.dump_json(Path(kw['summary_dir']) / 'exposure.json', exposure)
    return result, parity, health
