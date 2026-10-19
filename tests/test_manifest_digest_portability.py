"""Regression for the HOLD244 Kaggle smoke's pandas-null manifest mismatch."""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP/EXP002/harness'))
import npx_validation as N


def frame(value):
    return pd.DataFrame(dict(np_source_row=[0], molecule_id=['q'], inchikey14=['stored'],
                             metric_key=['official'], adduct=['[M+H]+'],
                             instrument_type=pd.Series([value], dtype=object)))


@pytest.mark.parametrize('value', [None, np.nan, pd.NA])
def test_null_digest_matches_existing_nan_contract(value):
    expected = hashlib.sha256(b'0|q|stored|official|[M+H]+|nan').hexdigest()
    assert N.manifest_digest(frame(value)) == expected


def test_nonnull_digest_and_literal_none_are_unchanged():
    for value in ['timsTOF', 'Orbitrap', 'None', 'nan', '']:
        assert N.manifest_digest(frame(value)) == hashlib.sha256(
            f'0|q|stored|official|[M+H]+|{value}'.encode()).hexdigest()
    assert N.manifest_digest(frame('None')) != N.manifest_digest(frame(None))


def test_digest_keeps_row_order_canonical_but_detects_content_changes():
    a = pd.concat([frame(None), frame('timsTOF')], ignore_index=True)
    a['np_source_row'] = [0, 1]
    assert N.manifest_digest(a) == N.manifest_digest(a.iloc[::-1])
    b = a.copy()
    b.loc[1, 'instrument_type'] = 'Orbitrap'
    assert N.manifest_digest(a) != N.manifest_digest(b)
