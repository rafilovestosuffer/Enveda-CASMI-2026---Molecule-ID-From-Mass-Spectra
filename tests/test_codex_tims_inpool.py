import json
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'EXP/EXP002/harness'))
sys.path.insert(0, str(ROOT / 'EXP/EXP002/patches'))
import codex_tims_inpool as I
import npx_validation as N


def test_pool_presence_verifies_aliases_without_mutating_pool():
    truth = N.TruthSets.from_smiles(['CCO', 'CCC'])
    pool = pd.DataFrame({'smiles': ['COC', 'OCC', 'CCC'], 'key': ['a', 'b', 'c']})
    before = pool.copy(deep=True)
    labels = pd.DataFrame({'inchikey14': ['a', 'c']})
    assert I.pool_presence(pool, labels, truth)['complete']
    pd.testing.assert_frame_equal(pool, before)
    assert not I.pool_presence(pool.iloc[[0, 2]], labels, truth)['complete']


def test_inpool_build_preserves_both_pools_and_has_no_pubchem_purge(tmp_path, monkeypatch):
    import build_codex_tims_inpool as B
    monkeypatch.setattr(B.T.C.B, 'KDIR', tmp_path)
    folder = B.T.C.B.build('nospece2', smoke=True, bio='ccby')
    meta = json.loads((folder / 'kernel-metadata.json').read_text())
    nb = json.loads((folder / meta['code_file']).read_text())
    B.transform(nb, {'stored_keys': ['synthetic'], 'official_keys': ['synthetic']},
                {'manifest_sha256': 'synthetic', 'train_rows_dropped': {'dbdrop': 1}},
                {'cohort_labels_sha256': 'synthetic', 'fpnet_split_sha256': 'synthetic',
                 'files_sha256': {'class3_queries.parquet': 'queryhash'}}, meta['dataset_sources'])
    src = '\n'.join(''.join(c['source']) for c in B.T.C.B.code_cells(nb))
    assert 'T2.setup(pool_meta_path=' in src and 'T2.finalize(' in src
    assert 'C3.patch_pc_core' not in src
    assert 'NPX_MASK, NPX_SMOKE = ' in src and "'nospece2', True" in src
    assert 'assert not IS_RERUN' in src
    assert meta['is_private'] and not meta['enable_internet']
