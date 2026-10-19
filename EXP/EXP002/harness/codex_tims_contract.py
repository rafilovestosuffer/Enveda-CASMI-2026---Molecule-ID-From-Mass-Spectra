"""Prepare a fixed timsTOF class-3 cohort; no GPU, queue, or submission changes.

Only metadata/structures are read from the parent population. No candidate ranks
or outcomes participate in selection. Outputs remain local competition data.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
from rdkit import RDLogger

import class3_validation as C3
import npx_validation as NV

ROOT = Path(__file__).resolve().parents[3]
SEED = 'codex-class3-tims-20261017'
N = 250


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def select(source, hold_keys, excluded_keys, n=N):
    needed = {'ik14', 'truth_taut', 'n_spec', 'n_timstof', 'only180'}
    if not needed <= set(source.columns) or source[list(needed)].isna().any().any():
        raise ValueError('Incomplete source metadata')
    if not source.truth_taut.is_unique or not source.ik14.is_unique:
        raise ValueError('Source identities must be unique')
    if not set(source.ik14) <= set(hold_keys):
        raise ValueError('Source contains identities outside HOLD')
    if set(source.truth_taut) & set(excluded_keys):
        raise ValueError('Source overlaps prior confirmation populations')
    if not (source.only180.eq(True) & source.n_spec.gt(0) & source.n_timstof.eq(source.n_spec)).all():
        raise ValueError('Source must be entirely enveda-180 timsTOF')
    if len(source) < n or n < 1:
        raise ValueError('Invalid fixed cohort size')
    out = source.copy()
    out['selection_hash'] = out.truth_taut.map(lambda k: hashlib.sha256(f'{SEED}|{k}'.encode()).hexdigest())
    return out.sort_values(['selection_hash', 'truth_taut']).head(n).reset_index(drop=True)


def prepare():
    RDLogger.DisableLog('rdApp.*')
    dest = ROOT / 'reports/val/codex_class3_tims_contract'
    if (dest / 'audit.json').exists():
        raise ValueError('Fixed contract already exists; do not silently overwrite it')
    frozen = {str(p): sha(p) for p in (ROOT / 'splits/FROZEN', ROOT / 'splits/cv_v1.json')}
    src = ROOT / 'reports/val/enveda-exp002-fwd-hold-h180/mols.parquet'
    split_path = ROOT / 'external/ds_foldsafe/split.parquet'
    split = pd.read_parquet(split_path, columns=['inchikey14', 'fold'])
    source = pd.read_parquet(src, columns=['ik14', 'truth_taut', 'n_spec', 'n_timstof', 'only180'])
    if len(source) != 1200:
        raise ValueError('Expected the existing 1200-query source population')
    npx = pd.read_csv(ROOT / 'reports/val/npx_contract/val_labels.csv')
    old = json.loads((ROOT / 'reports/val/codex_class3_contract/cohort.json').read_text())
    npx_keys = set(C3.metric_keys(npx.smiles).values())
    if None in npx_keys:
        raise ValueError('Invalid NPX identity')
    selected = select(source, set(split.loc[split.fold == 'hold', 'inchikey14']), npx_keys | set(old['official_keys']))
    cohort = dict(stored_keys=sorted(selected.ik14), official_keys=sorted(selected.truth_taut))
    print('tims contract: fixed 250 identities; selecting spectra', flush=True)
    train = ROOT / 'data/raw/train.parquet'
    man, labels, _, queries, smiles, info = C3.build_queries(train, cohort)
    if set(labels.metric_key) != set(selected.truth_taut):
        raise ValueError('Query structures disagree with the selected official identities')
    if len(labels) != N or not queries.instrument_type.str.lower().str.contains('timstof', regex=False).all():
        raise ValueError('Query population is not entirely timsTOF')
    # C3 chooses enveda-180 when available. Verify every selected identity has six
    # or fewer eligible enveda-180 spectra and no other source is needed.
    import pyarrow.dataset as ds
    metadata = ds.dataset(train, format='parquet').to_table(
        columns=['inchikey14', 'ingest_lib', 'instrument_type', 'adduct'],
        filter=ds.field('inchikey14').isin(cohort['stored_keys'])).to_pandas()
    eligible = metadata[metadata.adduct.isin(C3.ADDUCTS)]
    if not eligible.ingest_lib.eq('enveda-180').all():
        raise ValueError('Unexpected alternative source in selected identities')
    truth = NV.TruthSets.from_smiles(smiles)
    print('tims contract: auditing equivalent-identity train purge', flush=True)
    _, purge = C3.train_drop_mask(train, 'dbdrop', truth, workers=4)
    if purge['equivalent_rows_remaining'] != 0:
        raise ValueError('Incomplete training purge')
    dest.mkdir(parents=True, exist_ok=True)
    selected.to_parquet(dest / 'selection.parquet', index=False)
    man.to_parquet(dest / 'query_manifest.parquet', index=False)
    labels.to_csv(dest / 'val_labels.csv', index=False)
    queries.to_parquet(dest / 'class3_queries.parquet', index=False)
    NV.dump_json(dest / 'cohort.json', cohort)
    NV.dump_json(dest / 'expect.json', dict(manifest_sha256=info['manifest_sha256'],
                                          train_rows_dropped={'dbdrop': purge['rows_dropped']}))
    audit = dict(status='PREPARED_NOT_INFERRED', selection_rule=SEED, parent_population=1200,
                 query=info, train=purge, official_overlap_npx=0, official_overlap_hold244=0,
                 source_sha256=sha(src), fpnet_split_sha256=sha(split_path),
                 frozen_sha256=frozen, code_sha256=sha(__file__),
                 class3_validation_sha256=sha(C3.__file__), npx_validation_sha256=sha(NV.__file__),
                 files_sha256={p.name: sha(p) for p in dest.iterdir() if p.is_file()},
                 caveat='Generator-independent population; previous E1/adduct exposure and pretrained exposure remain.')
    if any(sha(p) != h for p, h in frozen.items()):
        raise ValueError('Frozen split changed during preparation')
    NV.dump_json(dest / 'audit.json', audit)
    print(json.dumps(dict(status=audit['status'], query=info, train=purge,
                          official_overlap_npx=0, official_overlap_hold244=0)), flush=True)


if __name__ == '__main__':
    prepare()
