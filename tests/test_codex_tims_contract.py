"""Guard the independent cohort selection against leakage and outcome selection."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP/EXP002/harness'))
from codex_tims_contract import select


def source():
    return pd.DataFrame(dict(ik14=['a', 'b', 'c'], truth_taut=['x', 'y', 'z'],
                             target=['CCO', 'CCC', 'CC'], n_spec=[6, 2, 3],
                             n_timstof=[6, 2, 3], only180=[True] * 3))


def test_selection_does_not_depend_on_order_or_outcomes():
    a = source().assign(truth_fz_rank=[1, 2, 3])
    b = a.iloc[::-1].copy()
    b['truth_fz_rank'] = [500, 1, 99]
    assert select(a, {'a', 'b', 'c'}, set(), 2).ik14.tolist() == select(b, {'a', 'b', 'c'}, set(), 2).ik14.tolist()


@pytest.mark.parametrize('fault', ['duplicate', 'outside_hold', 'overlap', 'instrument', 'source', 'missing'])
def test_selection_rejects_population_drift(fault):
    x, hold, excluded = source(), {'a', 'b', 'c'}, set()
    if fault == 'duplicate':
        x.loc[1, 'truth_taut'] = 'x'
    elif fault == 'outside_hold':
        hold.remove('c')
    elif fault == 'overlap':
        excluded.add('z')
    elif fault == 'instrument':
        x.loc[1, 'n_timstof'] = 0
    elif fault == 'source':
        x.loc[1, 'only180'] = False
    else:
        x.loc[1, 'truth_taut'] = None
    with pytest.raises(ValueError):
        select(x, hold, excluded, 2)


def test_tims_package_is_isolated_and_preserves_production_ranking(tmp_path, monkeypatch):
    import ast
    import json
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'EXP/EXP002/patches'))
    import build_codex_tims_kernel as B
    monkeypatch.setattr(B.C.B, 'KDIR', tmp_path)
    folder = B.C.B.build('dbdrop', smoke=True, bio='ccby', gencfg='D')
    meta = json.loads((folder / 'kernel-metadata.json').read_text())
    nb = json.loads((folder / meta['code_file']).read_text())
    before = B.C.B.segments(nb)
    provenance = B.transform(nb, {'stored_keys': ['synthetic'], 'official_keys': ['synthetic']},
                             {'manifest_sha256': 'synthetic', 'train_rows_dropped': {'dbdrop': 1}},
                             True, {'cohort_labels_sha256': 'synthetic', 'fpnet_split_sha256': 'synthetic',
                                    'files_sha256': {'class3_queries.parquet': 'query-hash'}}, meta['dataset_sources'])
    assert B.C.B.segments(nb) == before
    assert provenance['population'] == B.POPULATION
    assert provenance['gencfg'] == 'D'
    setup = next(''.join(c['source']) for c in B.C.B.code_cells(nb) if 'NPX_MASK, NPX_SMOKE = ' in ''.join(c['source']))
    assert 'assert not IS_RERUN' in setup
    values = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(setup).body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
              and n.targets[0].id == 'NPX_BUILD'}
    assert values['NPX_BUILD']['tims_contract_query_sha256'] == 'query-hash'
    assert meta['is_private'] and not meta['enable_internet']


def test_primary_requires_full_finite_pair_and_does_not_promote_no_gain():
    import numpy as np
    from codex_tims_confirm import primary
    a = np.zeros(250)
    assert not primary(a, a)['primary_pass']
    assert primary(a, np.full(250, 0.1))['primary_pass']
    with pytest.raises(ValueError):
        primary(a[:10], a[:10])
    with pytest.raises(ValueError):
        primary(a, np.full(250, np.nan))


def test_new_population_cannot_pass_the_old_244_gate():
    import class3_confirm as C
    result = dict(smoke=False, molecules=250, mask='class3', healthy=True)
    health = dict(healthy=True, class3_mask_active=True, class3_pubchem_truth_violations=0,
                  class3_database_violations=dict.fromkeys(
                      ['base_pool', 'engine2', 'pubchem', 'dreams_tail', 'missing_metric_keys', 'malformed_base'], 0))
    parity = {'c020': {'identical': True}}
    with pytest.raises(ValueError):
        C.require_full_panel(result, health, parity)
    C.require_full_panel(result, health, parity, expected_n=250)
