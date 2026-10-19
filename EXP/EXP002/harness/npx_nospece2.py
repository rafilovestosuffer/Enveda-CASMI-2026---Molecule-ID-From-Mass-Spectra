"""NPX mask `nospece2`: nospec with the truth structure in BOTH engines' candidate pools. Embedded only in the
npx-nospece2 kernel; the lib/nospec/dbdrop/eng2bio kernels never load this file, so their code and blobs stay unchanged.

  nospece2  train.parquet purged exactly as nospec (every row of a metric-equivalent structure, all libraries, so no
            reference spectrum of the truth is searchable); engine-1 pool untouched (the truth stays, as in nospec);
            engine 2: the production pool (COCONUT U ChEBI/LIPID MAPS U purged-train structures) plus every held-out
            structure whose metric identity is not already in it, fingerprinted with engine 2's own fp_and_mass and
            merged in mass order. PubChem channel and DreaMS tail as nospec (production code).

Why: the hidden test's structures are not training structures, so a pool-present answer is a COCONUT/BIO structure
that BOTH engines can retrieve, without reference spectra. nospec drops the truth from engine 2 (its train-derived
part follows the purged file), so on nospec engine 2 can only add noise, and the panels hold no molecule where engine
2's top-1 is right and the fused list is wrong (expA67). Public calibrations say engine 2 matters (fusion off -0.059,
engine-2 rank-2 +0.002, larger engine-2 BIO set +0.005). This mask is the missing pool-present class.

Exposure: the engine-2 rankers / fingerprint models and the engine-1 ranker were trained with these structures
(NPX_README exposure table); engine 1 runs the fold-safe FPNet. Treat results as a ranking-rule diagnostic for the
both-pools class, not as unseen-structure evidence. Nothing here prints SMILES or labels.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

import npx_validation as NV

MASK = 'nospece2'
TRAIN_MASK = 'nospec'            # same train purge; train_drop_mask is called with this and the count asserted
SLUG = 'enveda-exp002-npx-nospece2'


# ------------------------------------------------------------------------------------------------ engine 2: add truth
def merge_pool(P, fp, mass, keys, smiles):
    """P (casmi_engine.build_pool output) plus extra rows, mass-sorted again, k2i rebuilt. Pure function."""
    n = len(P['keys'])
    if not len(keys):
        return P
    allfp = np.vstack([P['fp'], np.asarray(fp, dtype=P['fp'].dtype)])
    allmass = np.concatenate([np.asarray(P['mass'], np.float64), np.asarray(mass, np.float64)])
    allkeys = np.concatenate([np.asarray(P['keys'], object), np.asarray(keys, object)])
    allsmi = np.concatenate([np.asarray(P['smiles'], object), np.asarray(smiles, object)])
    o = np.argsort(allmass, kind='mergesort')
    out = dict(fp=allfp[o], mass=allmass[o], keys=allkeys[o], smiles=allsmi[o])
    for k, v in P.items():
        if k not in out and k != 'k2i':
            out[k] = v
    k2i = pd.Series(np.arange(len(o)), index=out['keys'])
    out['k2i'] = k2i[~k2i.index.duplicated()]
    assert len(out['keys']) == n + len(keys)
    return out


def wrap_eng_build_pool_add(E, add_json, truth_json, audit_path=None):
    """Engine 2 (subprocess): production pool, then the held-out structures it lacks (by metric identity)."""
    build_pool = E.build_pool

    def wrapped(L, workers):
        P = build_pool(L, workers)
        truth = NV.TruthSets.from_json(truth_json)
        hit = truth.match_array(P['smiles'], max(1, int(workers)))
        present = {NV.canonicalize_smiles_to_ik14(s) for s in np.asarray(P['smiles'], object)[hit]} & truth.official
        rows = json.loads(Path(add_json).read_text())
        fp, mass, keys, smis, failed = [], [], [], [], 0
        for smi, ik in rows:
            if NV.canonicalize_smiles_to_ik14(smi) in present:
                continue
            r = E.fp_and_mass(smi)
            if r is None or not np.isfinite(r[1]):
                failed += 1
                continue
            fp.append(r[0]); mass.append(r[1]); keys.append(ik); smis.append(smi)
        out = merge_pool(P, fp, mass, keys, smis)
        after = truth.match_array(out['smiles'], max(1, int(workers)))
        ids_after = {NV.canonicalize_smiles_to_ik14(s) for s in np.asarray(out['smiles'], object)[after]} & truth.official
        audit = dict(mask=MASK, pool_rows_before=int(len(P['keys'])), pool_rows_after=int(len(out['keys'])),
                     truth_identities_present_before=len(present), truth_rows_added=len(keys), add_failed=failed,
                     truth_identities_present_after=len(ids_after), npx_identities=len(truth.official))
        print('npx nospece2: engine-2 pool +', len(keys), 'held-out structures; identities present',
              len(present), '->', len(ids_after), 'of', len(truth.official), flush=True)
        if audit_path:
            Path(audit_path).write_text(json.dumps(audit, indent=1))
        return out
    return wrapped


ENG_BLOCK = ('''    if os.environ.get('NPX_ADD_TRUTH_JSON'):      # npx nospece2 validation: held-out structures join the engine-2 pool
        sys.path.insert(0, os.environ['NPX_CODE'])
        import npx_nospece2 as N2
        E.build_pool = N2.wrap_eng_build_pool_add(E, os.environ['NPX_ADD_TRUTH_JSON'], os.environ['NPX_E2_TRUTH_JSON'],
                                                  os.environ.get('NPX_ENG_AUDIT'))
''')


def patch_eng_runner_file(path):
    p = Path(path)
    p.write_text(NV._replace_once(p.read_text(), NV.ENG_ANCHOR, NV.ENG_ANCHOR + ENG_BLOCK, 'eng_runner nospece2'))


# ------------------------------------------------------------------------------------------------ kernel setup
def setup(*, train_path, truth, labels, expect_rows_dropped, summary_dir, code_dir, workers=4):
    """Validation-cell part: nospec train purge (count asserted) and the env for the engine-2 pool addition.
    labels: all 250 held-out rows (smiles, inchikey14), SMOKE included, so the pool is the same in smoke and full."""
    drop, tstats = NV.train_drop_mask(train_path, TRAIN_MASK, truth, workers=workers)
    tstats = dict(tstats, mask=MASK, train_mask=TRAIN_MASK)
    assert tstats['rows_dropped'] == expect_rows_dropped, 'nospece2 train purge count differs from local'
    truth.to_json('/tmp/npx_truth.json')
    rows = [[str(s), str(k)] for s, k in zip(labels['smiles'], labels['inchikey14'])]
    Path('/tmp/npx_add_truth.json').write_text(json.dumps(rows))
    os.environ.update(NPX_ADD_TRUTH_JSON='/tmp/npx_add_truth.json', NPX_E2_TRUTH_JSON='/tmp/npx_truth.json',
                      NPX_CODE=code_dir, NPX_ENG_AUDIT=os.path.join(summary_dir, 'engine2_pool_add.json'))
    assert 'NPX_TRUTH_JSON' not in os.environ and 'CASMI_DROP_PIDS' not in os.environ, 'dbdrop env must stay unset'
    return drop, tstats


# ------------------------------------------------------------------------------------------------ final cell
def finalize(**kw):
    """NV.finalize (nospec behaviour), then the engine-2 pool audit: healthy only if every held-out identity is in
    the engine-2 pool after the addition and none failed to fingerprint."""
    result, parity, health = NV.finalize(**kw)
    summary_dir = Path(kw['summary_dir'])
    audit_p = summary_dir / 'engine2_pool_add.json'
    audit = json.loads(audit_p.read_text()) if audit_p.is_file() else None
    ok = bool(audit is not None and audit.get('add_failed') == 0
              and audit.get('truth_identities_present_after') == audit.get('npx_identities'))
    health.update(engine2_pool_add=audit, engine2_pool_complete=ok, healthy=bool(result['healthy'] and ok))
    result.update(mask=MASK, healthy=bool(result['healthy'] and ok), engine2_pool_add=audit)
    NV.dump_json(summary_dir / 'npx_result.json', result)
    NV.dump_json(summary_dir / 'channel_health.json', health)
    return result, parity, health
