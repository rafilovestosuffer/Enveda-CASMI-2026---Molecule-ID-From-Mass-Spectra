"""Guard against false engine-2 rejection and falsely independent mask counts."""
from pathlib import Path
import sys
import json

import numpy as np
import pandas as pd

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP/EXP002/harness'))
import engine2_support_audit as A


def identity(s):
    return None if s in (None, '', 'invalid') else s.replace('_alias', '')


def test_engine2_rescue_and_displacement_are_both_measured():
    lists = {'a': ['X', 'Y', 'T'], 'b': ['X', 'U', 'Y']}
    engines = {'a': {'smiles': ['T']}, 'b': {'smiles': ['Z']}}
    r = A.analyze_lists(lists, engines, {'a': 'T', 'b': 'U'}, identity, identity)
    assert r['counts']['engine2_head_correct_final_head_wrong'] == 1
    assert r['counts']['top1_changed'] == 0
    assert r['paired']['wins'] == r['paired']['losses'] == 1
    assert r['paired']['delta'] == pytest.approx(0)
    assert r['can_observe_engine2_rank2_rescue']
    assert r['strata']['engine2_truth_present']['delta'] == pytest.approx(1/6)


def test_blind_panel_does_not_claim_it_can_observe_rescue():
    r = A.analyze_lists({'a': ['X', 'T']}, {'a': {'smiles': ['Z']}}, {'a': 'T'}, identity, identity)
    assert not r['can_observe_engine2_rank2_rescue']
    assert r['paired']['losses'] == 1
    assert r['strata']['engine2_truth_present']['delta'] is None


def test_zero_positive_query_remains_in_denominator():
    r = A.analyze_lists({'a': ['X']}, {'a': {'smiles': ['Z']}}, {'a': 'T'}, identity, identity)
    assert r['molecules'] == r['paired']['n_queries'] == 1
    assert r['baseline_mrr'] == r['overlay_mrr'] == 0


def test_metric_alias_uses_existing_rank2_and_preserves_head():
    r = A.analyze_lists({'a': ['X', 'T_alias', 'T']}, {'a': {'smiles': ['T']}},
                        {'a': 'T'}, identity, identity)
    assert r['tags']['already_rank2'] == 1
    assert r['paired']['delta'] == 0
    assert r['counts']['top1_changed'] == 0
    assert r['counts']['engine2_head_correct_final_head_wrong'] == 1
    assert not r['can_observe_engine2_rank2_rescue']


def test_rank25_loss_is_counted():
    old = [f'X{i}' for i in range(24)] + ['T']
    r = A.analyze_lists({'a': old}, {'a': {'smiles': ['Z']}}, {'a': 'T'}, identity, identity)
    assert r['counts']['truth_lost_from_top25'] == 1
    assert r['paired']['delta'] == pytest.approx(-1/25)


@pytest.mark.parametrize('engines,lists', [({}, {'a': ['X']}), ({'a': {}}, {}),
                                         ({'a': {}}, {'a': ['X'], 'extra': ['X']})])
def test_incomplete_prediction_groups_refused(engines, lists):
    with pytest.raises(ValueError, match='prediction IDs'):
        A.analyze_lists(lists, engines, {'a': 'T'}, identity, identity)


def test_clustered_bootstrap_does_not_count_repeated_identity_as_independent():
    result = A.paired_summary([0, 0, 1], [1, 1, 0], ['same', 'same', 'other'])
    assert result['n_queries'] == 3 and result['n_identities'] == 2
    assert result['delta'] == 0
    assert result['wins'] == result['losses'] == 1


def test_invalid_first_engine_candidate_does_not_fall_through_to_correct_second():
    r = A.analyze_lists({'a': ['X', 'T']}, {'a': {'smiles': ['invalid', 'T']}},
                        {'a': 'T'}, identity, identity)
    assert r['tags']['invalid_x2'] == 1
    assert r['counts']['engine2_head_correct'] == 0
    assert r['counts']['engine2_truth_any_rank'] == 1
    assert r['paired']['delta'] == 0


def test_current_cells_are_literal_production_ranking_and_compile():
    cells = A.current_base_cells()
    assert cells['cross'] == ''
    assert 'or (rel > 150.0):' in cells['merge']
    for name, source in cells.items():
        compile(source, name, 'exec')


def test_database_uses_official_tautomer_identity_and_finite_mass(tmp_path):
    truth = 'Oc1ccccn1'
    alias = 'O=c1cccc[nH]1'
    key = A.NV.canonicalize_smiles_to_ik14(truth)
    manifest = pd.DataFrame([dict(np_source_row=0, molecule_id='synthetic', inchikey14='stored_truth',
                                 metric_key=key, adduct='[M+H]+', instrument_type='synthetic')])
    manifest.to_parquet(tmp_path / 'query_manifest.parquet')
    pd.DataFrame([dict(molecule_id='synthetic', inchikey14='stored_truth', smiles=truth)]).to_csv(
        tmp_path / 'val_labels.csv', index=False)
    (tmp_path / 'kernel_expect.json').write_text(json.dumps(dict(manifest_sha256=A.NV.manifest_digest(manifest))))
    db = pd.DataFrame([dict(smiles=alias, inchikey14='different_stored', source='synthetic', monoisotopic_mass=95.),
                       dict(smiles=truth, inchikey14='stored_truth', source='excluded', monoisotopic_mass=np.nan)])
    p = tmp_path / 'bio.parquet'
    db.to_parquet(p)
    result = A.database_audit(p, tmp_path)
    assert result['stored_key_overlap'] == 0
    assert result['official_metric_overlap'] == 1
    assert result['database_rows'] == 2 and result['finite_mass_rows'] == 1
    assert result['by_first_witness_source'] == {'synthetic': 1}
    manifest.loc[0, 'adduct'] = '[M-H]-'
    manifest.to_parquet(tmp_path / 'query_manifest.parquet')
    with pytest.raises(ValueError, match='manifest changed'):
        A.database_audit(p, tmp_path)


def test_membership_shortcut_keeps_unresolved_isomers_and_verifies_stored_keys(tmp_path):
    smiles = ['CCCO', 'CC(O)C', 'c1ccccc1']
    keys = [A.NV.canonicalize_smiles_to_ik14(s) for s in smiles]
    lab = pd.DataFrame(dict(molecule_id=['a', 'b', 'c'], inchikey14=['a', 'b', 'c'], smiles=smiles))
    lab.to_csv(tmp_path / 'val_labels.csv', index=False)
    manifest = lab.drop(columns='smiles').assign(np_source_row=[0, 1, 2], metric_key=keys,
                                                adduct='[M+H]+', instrument_type='synthetic')
    manifest.to_parquet(tmp_path / 'query_manifest.parquet')
    (tmp_path / 'kernel_expect.json').write_text(json.dumps(dict(manifest_sha256=A.NV.manifest_digest(manifest))))
    db = pd.DataFrame(dict(smiles=['CCCO', 'CCCO', 'CC(O)C'], inchikey14=['a', 'c', 'different'],
                           source=['first', 'false_stored_hit', 'second'], monoisotopic_mass=[60., 60., 60.]))
    p = tmp_path / 'bio.parquet'
    db.to_parquet(p)
    result = A.database_audit(p, tmp_path)
    assert result['official_metric_overlap'] == 2
    assert result['by_first_witness_source'] == {'first': 1, 'second': 1}
    assert result['supported_fraction'] == pytest.approx(2/3)
