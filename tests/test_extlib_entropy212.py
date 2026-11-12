"""Numerical and leakage-prevention contracts for the new spectral matcher."""
import numpy as np
import pytest

pytest.importorskip('ms_entropy')
from EXP.EXP002.extlib.expA212.lab import clean_entropy, cosine, entropy_score, matched_peaks


def test_identical_fragment_spectra_and_symmetry():
    a = clean_entropy([40, 60, 80, 100], [1, 2, 3, 4], 150)
    b = clean_entropy([40.005, 60.005, 80.005, 100.005], [4, 3, 2, 1], 150)
    assert entropy_score(a, a) == pytest.approx((1, 4), abs=1e-6)
    assert entropy_score(a, b)[0] == pytest.approx(entropy_score(b, a)[0], abs=1e-6)


def test_precursor_only_similarity_cannot_pass():
    a = clean_entropy([40, 60, 80, 149, 150], [1, 1, 1, 100, 100], 150)
    assert len(a) == 3
    assert entropy_score(a, a) == (0.0, 3)


def test_centroiding_does_not_inflate_match_count():
    a = clean_entropy([40, 40.005, 40.01, 60, 80, 100], [1, 1, 1, 1, 1, 1], 150)
    assert len(a) == 4
    assert matched_peaks(a, a) == 4
    assert np.diff(a[:, 0]).min() > 0.03


def test_disjoint_and_empty_spectra():
    a = clean_entropy([40, 60, 80, 100], [1, 1, 1, 1], 150)
    b = clean_entropy([45, 65, 85, 105], [1, 1, 1, 1], 150)
    assert entropy_score(a, b) == (0.0, 0)
    assert entropy_score(a, np.empty((0, 2), dtype=np.float32)) == (0.0, 0)


def test_cosine_uses_one_to_one_matching():
    score, n = cosine(np.array([40., 40.005]), np.ones(2), np.array([40.]), np.ones(1))
    assert n == 1
    assert score == pytest.approx(1 / np.sqrt(2))


def test_metric_duplicates_preserve_both_independent_maxima():
    import pandas as pd
    from EXP.EXP002.extlib.expA212.evaluate import collapse_metric_rows, key
    # Equivalent SMILES, opposite channel maxima: selecting one raw row loses evidence.
    rows = []
    for smi, ab, ent in [('CCO', .85, .4), ('OCC', .3, .95)]:
        rows.append({'truth_smiles': smi, 'AB_score': ab, 'ENT_score': ent,
                     'AB_npk': 4, 'ENT_npk': 4, 'AB_smiles': 'CCO',
                     'ENT_smiles': 'CCO', 'AB_src': 'A', 'ENT_src': 'B'})
    labels = pd.DataFrame([{'metric_key': key('CCO'), 'molecule_id': 'synthetic_0'}])
    result = collapse_metric_rows(pd.DataFrame(rows), labels)
    assert len(result) == 1
    assert result.iloc[0].AB_score == .85
    assert result.iloc[0].ENT_score == .95
    assert not (result.iloc[0].AB_score < .8)  # fallback must remain blocked


def test_parity_rejects_incomplete_and_changed_baselines():
    import pandas as pd
    from EXP.EXP002.extlib.expA212.evaluate import baseline_parity
    actual = pd.DataFrame([{'mid': 'synthetic_0', 'AB_score': .8, 'AB_smiles': 'CCO'}])
    old = pd.DataFrame([{'mid': 'synthetic_0', 'AB_cos': .8, 'AB_smiles': 'CCO'}])
    assert baseline_parity(actual, old)['pass']
    assert not baseline_parity(actual, old.iloc[:0])['pass']
    changed = old.copy()
    changed['AB_smiles'] = 'CCC'
    assert not baseline_parity(actual, changed)['pass']


def test_rank_operations_keep_existing_head_and_cut_at_25():
    from EXP.EXP002.extlib.expA212.evaluate import put
    assert put(['CCO', 'CCC'], 'CCO', 1) == ['CCO', 'CCC']
    assert put(['CCC', 'CCO', 'CCN'], 'CCO', 0) == ['CCO', 'CCC', 'CCN']
    assert len(put([str(i) for i in range(25)], 'new', 0)) == 25
