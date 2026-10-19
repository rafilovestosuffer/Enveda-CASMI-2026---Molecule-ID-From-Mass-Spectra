"""Synthetic regression tests for label-blind selection and ranking attribution."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP/EXP002/harness'))
import final_ranking_audit as A


def fixture(monkeypatch):
    monkeypatch.setattr(A, 'formula', lambda s: s.split(':')[0])
    return dict(key=lambda s: s.replace('_alias', ''),
                base={'m': [['F:a', 'F:a_alias', 'F:b'], [], .5, [], []]},
                pc={'m': {'pc': ['G:c']}}, eng={'m': {'smiles': ['F:a', 'H:d']}},
                ice={'m': {'F:a': 0., 'F:b': float('nan')}}, gl={}, e1={},
                lab=pd.DataFrame({'smiles': ['F:b']}, index=['m']))


def test_metric_aliases_deduplicate_and_zero_is_observed(monkeypatch):
    data = fixture(monkeypatch)
    rows = A.candidate_features(data, 'm', ['F:a', 'F:b'])
    assert len(rows) == 4
    a = next(r for r in rows if r['smiles'] == 'F:a')
    b = next(r for r in rows if r['smiles'] == 'F:b')
    assert a['base_rr'] == a['engine2_rr'] == a['final_rr'] == 1
    assert a['ice_score'] == 0 and a['ice_missing'] == 0
    assert np.isnan(b['ice_score']) and b['ice_missing'] == 1
    assert all('target' not in r for r in rows)


def test_selection_never_injects_truth_outside_prefix(monkeypatch):
    data = fixture(monkeypatch)
    data['base']['m'][0] = [f'F:x{i}' for i in range(60)] + ['F:b']
    before = A.candidate_features(data, 'm', ['G:c'])
    data['lab'].loc['m', 'smiles'] = 'UNSEEN'
    after = A.candidate_features(data, 'm', ['G:c'])
    assert [r['candidate_key'] for r in before] == [r['candidate_key'] for r in after]
    assert 'F:b' not in {r['candidate_key'] for r in before}


def test_zero_positive_groups_remain_in_recall_denominator(monkeypatch):
    data = fixture(monkeypatch)
    data['lab'].loc['m', 'smiles'] = 'UNSEEN'
    result, rows, groups = A.diagnose(data, {}, {'m': ['F:a']}, A.formula)
    assert result['union_recall'] == 0 and result['zero_positive_groups'] == 1
    assert len(groups) == 1 and groups[0]['positives'] == 0
    assert rows and not any(r['target'] for r in rows)


def test_attribution_and_stage_delta(monkeypatch):
    data = fixture(monkeypatch)
    final = {'m': ['F:a', 'F:b']}
    result, _, _ = A.diagnose(data, {'merge': {'m': ['F:b', 'F:a']}, 'consensus': final}, final, A.formula)
    assert result['error_buckets'] == {'same_formula_wrong_head': 1}
    assert result['stages']['consensus']['correct_heads_lost'] == 1
    assert result['stages']['consensus']['delta'] == -.5
    assert result['forward_coverage']['ice']['final_scored'] == 1
    assert result['forward_coverage']['ice']['both_head_and_truth_scored_on_errors'] == 0


def test_invalid_truth_fails_closed():
    with pytest.raises(ValueError, match='truth'):
        A.rr(['invalid'], None, lambda s: None)


def test_generated_provenance_is_not_confused_with_pool_membership(monkeypatch):
    data = fixture(monkeypatch)
    data['base']['m'][4] = ['F|gen', 'F|gen', 'F']
    rows = A.candidate_features(data, 'm', ['F:a', 'F:b'])
    by_key = {r['candidate_key']: r for r in rows}
    assert by_key['F:a']['base_generated'] == 1
    assert by_key['F:b']['base_generated'] == 0
    assert by_key['F:a']['base_present'] == by_key['F:b']['base_present'] == 1
