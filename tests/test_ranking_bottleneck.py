from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP/EXP002/harness'))
import ranking_bottleneck as B


def test_attribution_separates_retrieval_loss_from_ranking_loss(monkeypatch):
    # Synthetic tokens, not molecular data: one missing, one PC-only lost,
    # one correct candidate demoted, one correctly ranked.
    ids = ['a', 'b', 'c', 'd']
    data = dict(lab=pd.DataFrame({'smiles': ['truth'] * 4}, index=ids), key=lambda s: s,
                meta={}, base={'c': [['truth']], 'd': [['truth']]}, eng={})
    pred = pd.DataFrame({'molecule_id': ids, 'smiles': ['wrong', 'wrong', 'wrong;truth', 'truth']})
    monkeypatch.setattr(B.PR, 'replay', lambda *a: (pred, {'b': ['truth']}, {'merge': {}}))
    r = B.diagnose(data)
    assert r['missing_from_all_channels'] == 1
    assert r['available_but_lost_from_final25'] == 1
    assert r['available_but_not_rank1'] == 2
    assert r['pubchem_only_truths'] == r['pubchem_only_lost_from_final25'] == 1
    assert r['channels']['final']['mrr25'] == 0.375
    assert r['oracle_union_mrr_ceiling'] == 0.75


def test_missing_truth_cannot_match_invalid_candidate():
    with pytest.raises(ValueError):
        B.rank(['invalid'], None, lambda s: None)
