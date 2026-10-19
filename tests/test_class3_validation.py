"""Pre-inference class-3 purge tests; all molecules/scores here are synthetic."""
import importlib.util
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from rdkit import Chem

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'EXP/EXP002/harness'))
import class3_validation as C3
import npx_validation as NV


def load_pc(monkeypatch):
    monkeypatch.setenv('CASMI_PC_N1', '2')
    monkeypatch.setenv('CASMI_POP_LAM', '1')
    monkeypatch.setenv('CASMI_POP_DIR', 'synthetic')
    monkeypatch.delenv('CASMI_S1_MODELS', raising=False)
    source = (ROOT / 'vendor/fork_src/pc/probe_core2.py').read_text()
    ns = {'__name__': 'class3_test_core'}
    exec(C3.patch_pc_core(source), ns)
    def fp(s):
        return np.asarray([1, 0] if Chem.MolFromSmiles(s).GetNumAtoms() == 2 else [0, 1], np.float32)
    class Gen:
        def GetFingerprintAsNumPy(self, mol):
            return fp(Chem.MolToSmiles(mol))
    ns['_W'].update(chem=SimpleNamespace(raw_fingerprint=fp, score_key=lambda s: s), Chem=Chem, ecfp4=Gen(),
                    mass=np.array([100., 100., 100.]), raw_e=np.array([0, 1]), sel_e=np.array([0, 1]),
                    bits=np.array([0, 1]), pool_keys=set(), ls=np.array([9999., 0., 3.]), lp=np.zeros(3))
    ns['_window'] = lambda _: ['CCO', 'CC', 'CCC']
    ns['_class3_blocked'] = lambda s: s == 'CCO'
    return ns


def test_mask_precedes_shortlist_and_preserves_popularity_alignment(monkeypatch):
    ns = load_pc(monkeypatch)
    result = ns['probe_one_pop'](('q', 100., np.array([1., 0.])))
    assert result[1] == ['CCC', 'CC']  # popularity still belongs to original row 2
    assert result[4]['class3_dropped_before_fingerprint'] == 1
    assert result[4]['n_pass1'] == 2
    assert result[4]['fz_top'] == 1.0


def test_mask_applies_to_plain_branch_and_refills_shortlist(monkeypatch):
    ns = load_pc(monkeypatch)
    result = ns['_probe_one0'](('q', 100., np.array([1., 0.])))
    assert result[1] == ['CC', 'CCC']
    assert result[4]['n_pass1'] == 2


def test_pc_patch_rejects_unknown_or_already_patched_source():
    with pytest.raises(ValueError):
        C3.patch_pc_core('x = 1')
    source = (ROOT / 'vendor/fork_src/pc/probe_core2.py').read_text()
    with pytest.raises(ValueError):
        C3.patch_pc_core(C3.patch_pc_core(source))


def test_mask_is_inert_unset_and_matches_metric_alias(tmp_path, monkeypatch):
    ns = {'os': os}
    exec(C3.PC_HELPER, ns)
    monkeypatch.delenv('CLASS3_TRUTH_JSON', raising=False)
    assert not ns['_class3_blocked']('CCO')
    p = tmp_path / 'truth.json'
    NV.TruthSets.from_smiles(['CCO']).to_json(p)
    monkeypatch.setenv('CLASS3_TRUTH_JSON', str(p))
    monkeypatch.setenv('NPX_CODE', str(ROOT / 'EXP/EXP002/harness'))
    assert ns['_class3_blocked']('OCC')
    assert not ns['_class3_blocked']('COC')  # same composition, different identity


def test_train_purge_preserves_unrelated_npx_rows(tmp_path):
    p = tmp_path / 'train.parquet'
    pd.DataFrame({'normalized_smiles': ['CCO', 'OCC', 'COC'],
                  'ingest_lib': ['other', 'other', NV.NP_LIB]}).to_parquet(p)
    drop, stats = C3.train_drop_mask(p, 'dbdrop', NV.TruthSets.from_smiles(['CCO']))
    assert drop.tolist() == [True, True, False]
    assert stats['rows_dropped'] == 2 and stats['equivalent_rows_remaining'] == 0


def test_queries_fixed_source_cap_and_smoke_preserves_purge_cohort(tmp_path):
    rows = []
    for smi in ['CCO', 'CCC']:
        for source, instrument, n in [('enveda-180', 'timsTOF', 8), ('other', 'Orbitrap', 12)]:
            for i in range(n):
                row = {c: None for c in NV.QUERY_COLS}
                row.update(normalized_smiles=smi, inchikey14=NV.canonicalize_smiles_to_ik14(smi),
                           ingest_lib=source, instrument_type=instrument,
                           adduct='[M+CH2O2-H]-' if smi == 'CCC' else '[M+H]+', precursor_mz=100.)
                rows.append(row)
    p = tmp_path / 'train.parquet'
    pd.DataFrame(rows).to_parquet(p)
    keys = sorted({r['inchikey14'] for r in rows})
    cohort = {'stored_keys': keys, 'official_keys': keys}
    full = C3.build_queries(p, cohort)
    smoke = C3.build_queries(p, cohort, 1)
    assert len(full[1]) == 2 and len(full[3]) == 12
    assert len(smoke[2]) == 1 and len(smoke[3]) == 6
    assert full[4] == smoke[4] and full[5]['manifest_sha256'] == smoke[5]['manifest_sha256']
    assert set(full[3].instrument_type) == {'timsTOF'}


@pytest.mark.parametrize('gencfg', [None, 'B', 'F', 'G'])
def test_isolated_notebook_build_preserves_ranking_and_compiles_pc(tmp_path, monkeypatch, gencfg):
    import ast
    sys.path.insert(0, str(ROOT / 'EXP/EXP002/patches'))
    import build_class3_kernel as builder
    monkeypatch.setattr(builder.B, 'KDIR', tmp_path)
    path = builder.B.build('dbdrop', smoke=True, bio='ccby', gencfg=gencfg)
    meta = json.loads((path / 'kernel-metadata.json').read_text())
    nb = json.loads((path / meta['code_file']).read_text())
    before = builder.B.segments(nb)
    builder.transform(nb, {'stored_keys': ['synthetic'], 'official_keys': ['synthetic']},
                      {'manifest_sha256': 'synthetic', 'train_rows_dropped': {'dbdrop': 1}}, True,
                      {'cohort_labels_sha256': 'synthetic'})
    assert builder.B.segments(nb) == before
    all_sources = [''.join(c['source']) for c in builder.B.code_cells(nb)]
    for i, source in enumerate(all_sources):
        compile(source, f'class3_test_cell_{i}', 'exec')
    setup = next(s for s in all_sources if 'NPX_MASK, NPX_SMOKE = ' in s)
    assert 'assert not IS_RERUN' in setup
    assert 'C3.train_drop_mask' in setup and "os.environ['CLASS3_TRUTH_JSON']" in setup
    assert 'class3_queries.parquet' in setup
    assert 'class3_queries_sha256' in setup
    if gencfg:
        assert f"'gencfg': '{gencfg}'" in setup
    assert meta['is_private'] and not meta['enable_internet']
    pc_cell = next(s for s in all_sources if 'C3.patch_pc_core(CORE + V17_PATCH)' in s)
    constants = {}
    for node in ast.parse(pc_cell).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ('CORE', 'V17_PATCH'):
            constants[node.targets[0].id] = ast.literal_eval(node.value)
    assert C3.patch_pc_core(constants['CORE'] + constants['V17_PATCH']).count("if _class3_blocked(s):") == 2


def test_paired_confirmation_rejects_population_model_budget_and_config_drift():
    import copy
    import class3_confirm as confirm
    fields = ('parent_sha256', 'cells_sha256', 'npx_validation.py_sha256', 'production_replay.py_sha256',
              'class3_module_sha256', 'cohort_labels_sha256', 'class3_contract_sha256', 'fpnet_split_sha256',
              'bio_dataset', 'ICE_BUDGET', 'GL_BUDGET', 'E1_BUDGET', 'engine1_fpnet', 'pc_models')
    meta = dict.fromkeys(fields, 'same')
    meta.update(dataset_sources=['private-synthetic-model'], PC_JOIN_N=0)
    a = dict(meta=meta, lab=pd.DataFrame({'smiles': ['CCO', 'CCC']}, index=['q1', 'q2']), key=lambda s: s)
    x = copy.deepcopy(a)
    x['meta']['gencfg'] = 'F'
    confirm.require_pair(a, x, 'same-query-hash', 'same-query-hash')
    with pytest.raises(ValueError):
        confirm.require_pair(a, x, 'query-a', 'query-x')
    for field in fields + ('dataset_sources', 'PC_JOIN_N', 'gencfg'):
        bad = copy.deepcopy(x)
        bad['meta'][field] = 'changed'
        with pytest.raises(ValueError):
            confirm.require_pair(a, bad, 'same', 'same')
    bad = copy.deepcopy(x)
    bad['lab'] = bad['lab'].iloc[::-1]
    with pytest.raises(ValueError):
        confirm.require_pair(a, bad, 'same', 'same')
    bad = copy.deepcopy(x)
    bad['lab'].iloc[0, 0] = 'COC'
    with pytest.raises(ValueError):
        confirm.require_pair(a, bad, 'same', 'same')


def test_cached_contract_rejects_manifest_and_purge_drift(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / 'EXP/EXP002/patches'))
    import build_class3_kernel as builder
    labels = pd.DataFrame({'metric_key': [f'k{i}' for i in range(244)],
                           'molecule_id': [f'q{i}' for i in range(244)]})
    man = labels.assign(inchikey14=labels.metric_key, np_source_row=range(244), adduct='[M+H]+', instrument_type='timsTOF')
    cohort = dict(official_keys=labels.metric_key.tolist(), stored_keys=labels.metric_key.tolist())
    expect = dict(manifest_sha256=NV.manifest_digest(man), train_rows_dropped={'dbdrop': 244})
    audit = dict(query=dict(manifest_sha256=expect['manifest_sha256'], spectra=244, molecules=244),
                 train=dict(rows_dropped=244, equivalent_rows_remaining=0), official_overlap_npx=0,
                 cohort_labels_sha256='same', fpnet_split_sha256='same')
    labels.to_csv(tmp_path / 'val_labels.csv', index=False)
    man.to_parquet(tmp_path / 'query_manifest.parquet')
    for n, v in [('cohort', cohort), ('expect', expect), ('audit', audit)]:
        (tmp_path / f'{n}.json').write_text(json.dumps(v))
    monkeypatch.setattr(builder, 'sha', lambda p: 'same')
    builder.load_contract(tmp_path)
    expect['train_rows_dropped']['dbdrop'] += 1
    (tmp_path / 'expect.json').write_text(json.dumps(expect))
    with pytest.raises(ValueError, match='audit'):
        builder.load_contract(tmp_path)
    expect['train_rows_dropped']['dbdrop'] -= 1
    (tmp_path / 'expect.json').write_text(json.dumps(expect))
    man.loc[0, 'adduct'] = '[M-H]-'
    man.to_parquet(tmp_path / 'query_manifest.parquet')
    with pytest.raises(ValueError, match='manifest'):
        builder.load_contract(tmp_path)


def test_confirmation_refuses_smoke_failed_health_and_missing_parity():
    import class3_confirm as confirm
    result = {'smoke': False, 'molecules': 244, 'mask': 'class3', 'healthy': True}
    health = {'healthy': True, 'class3_mask_active': True, 'class3_pubchem_truth_violations': 0,
              'class3_database_violations': dict.fromkeys(
                  ['base_pool', 'engine2', 'pubchem', 'dreams_tail', 'missing_metric_keys', 'malformed_base'], 0)}
    parity = {'c020': {'identical': True}}
    confirm.require_full_panel(result, health, parity)
    for bad in ({'smoke': True}, {'molecules': 10}, {'healthy': False}, {'mask': 'dbdrop'}):
        with pytest.raises(ValueError):
            confirm.require_full_panel(dict(result, **bad), health, parity)
    with pytest.raises(ValueError):
        confirm.require_full_panel(result, dict(health, class3_pubchem_truth_violations=1), parity)
    with pytest.raises(ValueError):
        confirm.require_full_panel(result, health, {})
    with pytest.raises(ValueError):
        confirm.require_full_panel(result, dict(health, class3_database_violations={}), parity)


def test_database_audit_checks_all_aliases_and_all_cohort_identities():
    data = {'base': {'q': [['generated', 'pool_alias', 'other'], [], 0, [], ['f|gen', 'f', 'f']]},
            'pc': {'q': {'pc': ['other_truth']}}, 'eng': {}, 'dreams': {'q': ['unknown']}}
    keys = {'generated': 'truth1', 'pool_alias': 'truth1', 'other': 'not_truth', 'other_truth': 'truth2'}
    audit = C3.database_route_violations(data, keys, {'truth1', 'truth2'})
    assert audit['base_pool'] == 1  # generated truth cannot hide a later pool alias
    assert audit['pubchem'] == 1  # even a different held-out molecule must be absent
    assert audit['missing_metric_keys'] == 1
    data['base']['q'][4] = []
    assert C3.database_route_violations(data, keys, {'truth1'})['malformed_base'] == 1


@pytest.mark.parametrize('origin,healthy', [('f|gen', True), ('f', False)])
def test_final_health_cannot_hide_pool_leak_behind_parent_health(tmp_path, monkeypatch, origin, healthy):
    stage = tmp_path / 'out/stage_cache'
    stage.mkdir(parents=True)
    for name, value in {'base': {'q': [['candidate'], [], 0, [], [origin]]}, 'pc': {}, 'eng': {},
                        'dreams': {}, 'metric_key': {'candidate': 'truth'}}.items():
        (stage / f'{name}.json').write_text(json.dumps(value))
    monkeypatch.setattr(NV, 'finalize', lambda **kw: (
        {'healthy': True, 'channel_truth_presence': {'pubchem': 0}}, {'c020': {'identical': True}}, {}))
    monkeypatch.setenv('CLASS3_TRUTH_JSON', 'synthetic')
    result, _, health = C3.finalize(out_dir=tmp_path / 'out', summary_dir=tmp_path / 'summary',
                                     truth=SimpleNamespace(official={'truth'}))
    assert result['healthy'] is healthy and health['healthy'] is healthy
    saved = json.loads((tmp_path / 'summary/channel_health.json').read_text())
    assert saved['healthy'] is healthy
