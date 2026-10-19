"""Obscure timsTOF in-pool diagnostic: purge spectra, retain both structure pools."""
import json
import os
from pathlib import Path

import pandas as pd
import class3_validation as C3
import npx_validation as NV
import npx_nospece2 as N2


def pool_presence(pool, labels, truth):
    """Verify one official-metric witness per identity, prioritizing stored-key hits."""
    col = next(c for c in ('smiles', 'smi', 'canonical_smiles', 'normalized_smiles') if c in pool)
    priority = pool['key'].isin(set(labels.inchikey14))
    pending = set(truth.official)
    checked = 0
    for part in (pool.loc[priority], pool.loc[~priority]):
        for smi in part[col]:
            checked += 1
            if NV.heavy_atom_composition(smi) not in truth.comps:
                continue
            pending.discard(NV.canonicalize_smiles_to_ik14(smi))
            if not pending:
                break
        if not pending:
            break
    return dict(pool_rows=len(pool), identities_required=len(truth.official),
                identities_present=len(truth.official) - len(pending), checked=checked,
                complete=not pending, pool_mutated=False)


def setup(*, train_path, truth, labels, expect_rows_dropped, summary_dir, code_dir,
          pool_meta_path, workers=4):
    if any(os.environ.get(k) for k in ('NPX_TRUTH_JSON', 'CASMI_DROP_PIDS', 'CLASS3_TRUTH_JSON')):
        raise ValueError('Database-absent environment must be unset for in-pool validation')
    # C3 purges equivalents of this cohort only, retaining unrelated NPX rows.
    drop, stats = C3.train_drop_mask(train_path, 'dbdrop', truth, workers=workers)
    if stats['rows_dropped'] != expect_rows_dropped or stats['equivalent_rows_remaining']:
        raise ValueError('Unexpected in-pool spectrum purge')
    stats.update(mask='tims-inpool', train_mask='cohort-equivalents-only')
    pool = pd.read_parquet(pool_meta_path)
    audit = pool_presence(pool, labels, truth)
    NV.dump_json(Path(summary_dir) / 'tims_engine1_pool.json', audit)
    if not audit['complete']:
        raise ValueError('Engine 1 does not contain every in-pool truth')
    truth.to_json('/tmp/npx_truth.json')
    Path('/tmp/npx_add_truth.json').write_text(json.dumps(
        [[str(s), str(k)] for s, k in zip(labels.smiles, labels.inchikey14)]))
    os.environ.update(NPX_ADD_TRUTH_JSON='/tmp/npx_add_truth.json',
                      NPX_E2_TRUTH_JSON='/tmp/npx_truth.json', NPX_CODE=code_dir,
                      NPX_ENG_AUDIT=str(Path(summary_dir) / 'engine2_pool_add.json'))
    return drop, stats


def finalize(**kw):
    result, parity, health = N2.finalize(**kw)
    summary = Path(kw['summary_dir'])
    audit = json.loads((summary / 'tims_engine1_pool.json').read_text())
    ok = bool(health['healthy'] and audit['complete'] and not os.environ.get('CLASS3_TRUTH_JSON'))
    result.update(mask='tims-inpool', population='HOLD-250-tims; NPX/HOLD244-disjoint', healthy=ok,
                  qualification='In-pool structure support with cohort-equivalent reference spectra removed; '
                                'pretrained exposure remains possible. Not a hidden-test score.')
    health.update(healthy=ok, engine1_pool_complete=audit['complete'], engine1_pool_audit=audit)
    NV.dump_json(summary / 'npx_result.json', result)
    NV.dump_json(summary / 'channel_health.json', health)
    exposure = [dict(row, validation_population=result['population']) for row in NV.EXPOSURE]
    NV.dump_json(summary / 'exposure.json', exposure)
    return result, parity, health
