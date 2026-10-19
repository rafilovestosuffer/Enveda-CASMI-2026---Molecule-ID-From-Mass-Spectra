"""NPX mask `eng2bio`: the engine-2 database route (expA68). Embedded only in the npx-eng2bio kernel; the lib/nospec/dbdrop
kernels never load this file, so their code and blobs stay byte-identical.

  eng2bio  train.parquet purged exactly as nospec/dbdrop (every row of a metric-equivalent structure, all libraries);
           engine-1 pool: metric-equivalents filtered out of every Pool.window (dbdrop code); PubChem channel: those
           pool rows count as absent (dbdrop code), so PubChem can return the truth; DreaMS mass tail purged (dbdrop
           code). Engine 2 keeps COCONUT and ChEBI/LIPID MAPS (BIO) untouched; its train-derived part follows the purged
           file, so the truth reaches engine 2 only through COCONUT/BIO. The engine-2 pool is audited, not filtered.

Why: the lib/nospec/dbdrop panels hold no molecule where engine 2's top-1 is right and the fused list is wrong
(reports/val/frontier_study.json), so engine-2 levers cannot be judged on them. Molecules whose truth is not in
COCONUT/BIO can only be found through PubChem or generation here; scores are reported for all 250 and for the
`eng2db` subset (truth identity present in the built engine-2 pool), which is the panel's decision population.

Nothing here prints SMILES or labels. The qualifying identity list goes to stage_cache (git-ignored), never npx_summary.
"""
from __future__ import annotations

import json
import os
import pickle
import time
from pathlib import Path

import numpy as np
import pandas as pd

import npx_validation as NV

MASK = 'eng2bio'
TRAIN_MASK = 'nospec'            # same train purge; train_drop_mask is called with this and the count asserted
SLUG = 'enveda-exp002-npx-eng2bio'
BIO_TAG = {'prvsiyan/chebi-lipidmaps-casmi26': 'prvsiyan', 'sergiomalv/casmi-chebi-lmsd-structures': 'ccby'}


def expect_name(bio_dataset):
    return f'eng2bio_expect_{BIO_TAG[bio_dataset]}.json'


# ------------------------------------------------------------------------------------------------ engine 2: audit only
def wrap_eng_build_pool_audit(build_pool, truth_json, audit_path=None, keys_path=None):
    """Engine 2 (subprocess): build the production pool unchanged and count the held-out identities it contains."""
    def wrapped(L, workers):
        P = build_pool(L, workers)
        truth = NV.TruthSets.from_json(truth_json)
        hit = truth.match_array(P['smiles'], max(1, int(workers)))
        ids = sorted({NV.canonicalize_smiles_to_ik14(s) for s in np.asarray(P['smiles'], object)[hit]} & truth.official)
        audit = dict(mask=MASK, pool_rows=int(len(P['keys'])), dropped_rows=0, truth_rows_present=int(hit.sum()),
                     truth_identities_present=len(ids), match=truth.last_stats)
        print('npx eng2bio: engine-2 pool kept; held-out identities present', len(ids), flush=True)
        if audit_path:
            Path(audit_path).write_text(json.dumps(audit, indent=1))
        if keys_path:
            Path(keys_path).write_text(json.dumps(ids))
        return P
    return wrapped


ENG_BLOCK = ('''    if os.environ.get('NPX_E2_TRUTH_JSON'):       # npx eng2bio validation: engine-2 pool audited, never filtered
        sys.path.insert(0, os.environ['NPX_CODE'])
        import npx_eng2bio as E2
        E.build_pool = E2.wrap_eng_build_pool_audit(E.build_pool, os.environ['NPX_E2_TRUTH_JSON'],
                                                    os.environ.get('NPX_ENG_AUDIT'), os.environ.get('NPX_E2_KEYS'))
''')


def patch_eng_runner_file(path):
    p = Path(path)
    p.write_text(NV._replace_once(p.read_text(), NV.ENG_ANCHOR, NV.ENG_ANCHOR + ENG_BLOCK, 'eng_runner eng2bio'))


# ------------------------------------------------------------------------------------------------ kernel setup
def setup(*, train_path, truth, pool_meta_path, expect, summary_dir, stage_dir, code_dir, workers=4):
    """Validation-cell part for eng2bio: train purge (nospec code, count asserted), engine-1 pool drop (dbdrop code, count
    asserted), env for the PubChem runner/core patches and the engine-2 audit. Returns (train drop, pids, purge stats)."""
    drop, tstats = NV.train_drop_mask(train_path, TRAIN_MASK, truth, workers=workers)
    tstats = dict(tstats, mask=MASK, train_mask=TRAIN_MASK)
    assert tstats['rows_dropped'] == expect['train_rows_dropped'], 'eng2bio train purge count differs from local'
    pids, absent, pstats = NV.pool_drop(pool_meta_path, truth, workers=workers)
    assert pstats['dropped_rows'] == expect['engine1_pool_dropped_rows'], 'eng2bio engine-1 pool drop differs from local'
    assert len(absent) == expect['engine1_absent_keys'], 'eng2bio PubChem absent-key count differs from local'
    np.save('/tmp/npx_drop_pids.npy', pids)
    open('/tmp/npx_drop_keys.txt', 'w').write('\n'.join(absent) + '\n')
    truth.to_json('/tmp/npx_truth.json')
    os.environ.update(CASMI_DROP_PIDS='/tmp/npx_drop_pids.npy', CASMI_DROP_KEYS='/tmp/npx_drop_keys.txt',
                      NPX_E2_TRUTH_JSON='/tmp/npx_truth.json', NPX_CODE=code_dir,
                      NPX_ENG_AUDIT=os.path.join(summary_dir, 'engine2_pool_audit.json'),
                      NPX_E2_KEYS=os.path.join(stage_dir, 'eng2_truth_keys.json'))
    assert 'NPX_TRUTH_JSON' not in os.environ, 'dbdrop engine-2 filter env must stay unset in eng2bio'
    return drop, pids, dict(train=tstats, engine1_pool=pstats)


# ------------------------------------------------------------------------------------------------ final cell
def violations(presence):
    """eng2bio purge violations: the truth must not come back through the engine-1 pool or the DreaMS tail. Engine 2
    holding it is the point of the mask; PubChem and generated candidates are allowed routes."""
    return {k: int(presence.get(k, 0)) for k in ('base_pool', 'dreams_tail')}


def subset_scores(lists, truth_keys, keyfn, keep):
    sub = {m: k for m, k in truth_keys.items() if m in keep}
    scores, rrs = {}, {}
    for v, l in lists.items():
        scores[v], rrs[v] = NV.score_lists(l, sub, keyfn)
    paired = {}
    for v in lists:
        for ref in ('c020', 'c009'):
            if ref in rrs and v != ref and v != 'production_c020':
                d = rrs[v] - rrs[ref]
                paired[f'{v}_vs_{ref}'] = dict(delta=float(d.mean()) if len(d) else None, wins=int((d > 0).sum()),
                                               losses=int((d < 0).sum()))
    return scores, paired


def finalize(**kw):
    """NV.finalize with the DreaMS tail purged (as dbdrop), then the eng2bio audit: violations, engine-2 pool audit vs
    the local expectation, and scores on the eng2db subset. Rewrites npx_result.json / channel_health.json."""
    truth, expect = kw['truth'], kw.pop('expect')
    orig = NV.dreams_candidates
    NV.dreams_candidates = lambda paths, targets, drop=None: orig(paths, targets, truth.matches)
    try:
        result, parity, health = NV.finalize(**kw)
    finally:
        NV.dreams_candidates = orig
    out_dir, summary_dir = Path(kw['out_dir']), Path(kw['summary_dir'])
    stage = out_dir / 'stage_cache'
    viol = violations(result['channel_truth_presence'])
    audit_p, keys_p = summary_dir / 'engine2_pool_audit.json', stage / 'eng2_truth_keys.json'
    audit = json.loads(audit_p.read_text()) if audit_p.is_file() else None
    e2_ids = set(json.loads(keys_p.read_text())) if keys_p.is_file() else set()
    data = kw['replay_module'].load_npx_stage(stage)
    lab = pd.read_csv(stage / 'val_labels.csv', dtype={'molecule_id': str})
    truth_keys = {str(m): kw['metric_key'](s) for m, s in zip(lab.molecule_id, lab.smiles)}
    keep = {m for m, k in truth_keys.items() if k in e2_ids}
    fl = stage / 'final_lists'
    lists = {p.stem: NV.read_lists(p) for p in sorted(fl.glob('*.csv'))}
    sub_scores, sub_paired = subset_scores(lists, truth_keys, data['key'], keep)
    audit_ok = (audit is not None and audit.get('dropped_rows') == 0
                and audit.get('truth_identities_present') == expect['engine2_db_identities'])
    e2 = dict(engine2_pool_audit=audit, engine2_db_identities_expected=expect['engine2_db_identities'],
              engine2_audit_matches_expect=bool(audit_ok), eng2db_molecules=len(keep),
              eng2bio_purge_violations=viol)
    healthy = bool(result['healthy'] and audit_ok and not any(viol.values()))
    health.update(e2, healthy=healthy)
    result.update(mask=MASK, healthy=healthy, eng2db=dict(molecules=len(keep), scores=sub_scores, paired=sub_paired),
                  eng2bio_audit=e2)
    NV.dump_json(summary_dir / 'npx_result.json', result)
    NV.dump_json(summary_dir / 'channel_health.json', health)
    return result, parity, health


# ------------------------------------------------------------------------------------------------ local expectations
class _SafeUnpickler(pickle.Unpickler):
    """coco_meta.pkl / bio_meta.pkl are third-party pickles: only plain numpy arrays and builtins may load."""
    OK = {('numpy.core.multiarray', '_reconstruct'), ('numpy._core.multiarray', '_reconstruct'), ('numpy', 'ndarray'),
          ('numpy', 'dtype'), ('numpy.core.multiarray', 'scalar'), ('numpy._core.multiarray', 'scalar')}

    def find_class(self, module, name):
        if (module, name) in self.OK:
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f'blocked {module}.{name}')


def engine2_db_smiles(coco_meta, bio_meta):
    """COCONUT rows plus the BIO rows whose key is not in COCONUT, as casmi_engine.build_pool merges them."""
    co = _SafeUnpickler(open(coco_meta, 'rb')).load()
    bm = _SafeUnpickler(open(bio_meta, 'rb')).load()
    bnew = ~pd.Series(bm['keys']).isin(set(co['keys'])).values
    return np.asarray(co['smiles'], object), np.asarray(bm['smiles'], object)[bnew]


def identities(truth, smiles, workers):
    hit = truth.match_array(smiles, workers)
    return {NV.canonicalize_smiles_to_ik14(s) for s in smiles[hit]} & truth.official


BIO_DATASETS = tuple(BIO_TAG)


def truth_from_contract(contract_dir):
    """The 250 NPX identities from the prepared contract (manifest digest + labels), without reading train.parquet.
    The train purge count is the nospec count already in kernel_expect.json; the kernel re-derives and asserts it."""
    contract_dir = Path(contract_dir)
    base = json.loads((contract_dir / 'kernel_expect.json').read_text(encoding='utf-8'))
    if NV.manifest_digest(pd.read_parquet(contract_dir / 'query_manifest.parquet')) != base['manifest_sha256']:
        raise AssertionError('query_manifest.parquet differs from kernel_expect.json')
    lab = pd.read_csv(contract_dir / 'val_labels.csv')
    truth = NV.TruthSets.from_smiles(lab.smiles.tolist())
    if len(lab) != base['query']['molecules'] or len(truth.official) != base['truth_sets']['official']:
        raise AssertionError('val_labels.csv does not give the contract truth sets')
    if set(lab.smiles.map(NV.canonicalize_smiles_to_ik14)) != truth.official:
        raise AssertionError('official keys of val_labels.csv differ from the truth set')
    return base, truth


def expect_main(argv=None):
    """Aggregate expectations for the eng2bio kernel (no rows): train purge, engine-1 pool drop, engine-2 identities."""
    import argparse
    root = Path(__file__).resolve().parents[3]
    ap = argparse.ArgumentParser(description=expect_main.__doc__)
    ap.add_argument('--contract', type=Path, default=root / 'reports/val/npx_contract')
    ap.add_argument('--pool-meta', type=Path, required=True, help='casmi26-v2-pool pool_meta.parquet')
    ap.add_argument('--coco-meta', type=Path, required=True, help='coconut-casmi26-candidates coco_meta.pkl')
    ap.add_argument('--bio-meta', type=Path, required=True, help='bio_meta.pkl of the BIO dataset the kernel attaches')
    ap.add_argument('--bio-dataset', required=True, choices=BIO_DATASETS)
    ap.add_argument('--out', type=Path, default=None)
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args(argv)
    t0 = time.time()
    base, truth = truth_from_contract(args.contract)
    info = dict(manifest_sha256=base['manifest_sha256'])
    tstats = dict(rows_dropped=base['train'][TRAIN_MASK]['rows_dropped'])
    _, absent, pstats = NV.pool_drop(args.pool_meta, truth, args.workers)
    co, bio_new = engine2_db_smiles(args.coco_meta, args.bio_meta)
    id_co, id_bio = identities(truth, co, args.workers), identities(truth, bio_new, args.workers)
    pm = pd.read_parquet(args.pool_meta, columns=['smiles'])
    id_e1 = identities(truth, pm.smiles.values.astype(object), args.workers)
    e2 = id_co | id_bio
    out = dict(mask=MASK, manifest_sha256=info['manifest_sha256'], train_mask=TRAIN_MASK, bio_dataset=args.bio_dataset,
               train_rows_dropped=tstats['rows_dropped'], engine1_pool_dropped_rows=pstats['dropped_rows'],
               engine1_absent_keys=len(absent), engine1_pool_identities=len(id_e1),
               engine2_db_identities=len(e2), engine2_coconut_identities=len(id_co),
               engine2_bio_only_identities=len(id_bio), engine2_db_not_engine1_pool=len(e2 - id_e1),
               engine1_pool_not_engine2_db=len(id_e1 - e2), npx_identities=len(truth.official),
               note=('engine2_db_identities counts metric identities in COCONUT plus BIO-not-in-COCONUT rows before '
                     'build_pool drops non-finite masses; the kernel asserts its own audit equals it (soft, in health).'),
               seconds=round(time.time() - t0))
    out_path = args.out or args.contract / expect_name(args.bio_dataset)
    out_path.write_text(json.dumps(out, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    expect_main()
