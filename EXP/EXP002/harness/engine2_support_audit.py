"""Read-only engine-2 validation support audit; never select a model on these results.

Counts database membership using the pinned official metric, not stored keys alone.
On cached NPX lists, applies the actual child-026 pure overlay functions and reports
opportunities, displacement losses, and paired CIs separately for every mask.
No raw structures, spectra, labels or molecule IDs are emitted. Database membership
is potential support, not evidence that a mass window/ranker retrieves that structure.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd
from rdkit import RDLogger, __version__ as rdkit_version

import npx_validation as NV

ROOT = Path(__file__).resolve().parents[3]
OVERLAY = ROOT / 'EXP/EXP002/children/child-026/e2r2_cell.py'
CURRENT_BASE = ROOT / 'EXP/EXP002/kernels/c025_c012_ccbybio/enveda-exp002-c025-c012-ccbybio.ipynb'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def overlay_functions():
    """Load only the two pure production functions; never execute notebook IO."""
    tree = ast.parse(OVERLAY.read_text(encoding='utf-8'))
    names = {'e2r2_make_key', 'e2r2_row'}
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == names
    scope = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(OVERLAY), 'exec'), scope)
    return scope['e2r2_make_key'], scope['e2r2_row']


def current_base_cells():
    """Actual c025 ranking cells, without training/inference or child-020's PC changes."""
    nb = json.loads(CURRENT_BASE.read_text(encoding='utf-8'))
    codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']

    def one(marker):
        hits = [s for s in codes if marker in s]
        if len(hits) != 1:
            raise ValueError(f'Expected one c025 cell for {marker}')
        return hits[0]

    stage = one('def gl_of(m):')
    merge = one('def promote(')
    return dict(helpers=stage[stage.index('def gl_of(m):'):stage.index('for m in list(BASE):')],
                cross='', within=stage[stage.index('for m in list(BASE):'):],
                merge=merge[:merge.index('samp = pd.read_csv')],
                fuse=one('def fuse2('), metric=one('def canonicalize_smiles_to_ik14('),
                overlay=one('def metric_fusion('), consensus=one('def consensus_backfill('))


def rr(tokens, truth, key):
    return next((1.0 / i for i, s in enumerate(tokens[:25], 1) if key(s) == truth), 0.0)


def paired_summary(before, after, identities, seed=20261016):
    """Bootstrap identities, keeping repeated query identities in one cluster."""
    groups = {}
    for a, b, k in zip(before, after, identities):
        groups.setdefault(k, []).append(b - a)
    delta = np.array([np.mean(v) for v in groups.values()], dtype=float)
    if not len(delta):
        return dict(n_queries=0, n_identities=0, delta=None, ci95=None, wins=0, losses=0)
    rng = np.random.default_rng(seed)
    means = np.array([rng.choice(delta, len(delta), replace=True).mean() for _ in range(4000)])
    return dict(n_queries=len(before), n_identities=len(delta), delta=float(delta.mean()),
                ci95=np.quantile(means, [0.025, 0.975]).tolist(),
                wins=int((delta > 0).sum()), losses=int((delta < 0).sum()))


def analyze_lists(lists, engines, truths, metric_key, identity):
    """Every labeled molecule is in the denominator; incomplete dumps fail loudly."""
    if not truths or set(lists) != set(truths) or not set(truths).issubset(engines):
        raise ValueError('Incomplete or extra prediction IDs; cannot evaluate a selected subset')
    make_key, transform = overlay_functions()
    insert_key = make_key(identity)
    before, after, ids = [], [], []
    counts, tags = Counter(), Counter()
    strata = {s: ([], [], []) for s in ('engine2_truth_present', 'engine2_truth_absent')}
    for mid in sorted(truths):
        truth = truths[mid]
        e = engines[mid].get('smiles') or []
        old = lists[mid]
        new, tag, _ = transform(old, e, insert_key)
        tags[tag] += 1
        a, b = rr(old, truth, metric_key), rr(new, truth, metric_key)
        e_present = any(metric_key(s) == truth for s in e)
        # Match the production selection of the first usable non-placeholder token.
        x = next((s.strip() for s in e if isinstance(s, str) and s.strip() not in ('', 'CCO')), None)
        e_top = x is not None and insert_key(x) is not None and metric_key(x) == truth
        counts['engine2_truth_any_rank'] += int(e_present)
        counts['engine2_head_correct'] += int(e_top)
        counts['engine2_head_correct_final_head_wrong'] += int(e_top and a != 1.0)
        counts['engine2_head_correct_below_rank2_or_absent'] += int(e_top and a < 0.5)
        counts['changed_rows'] += int(new != old)
        counts['top1_changed'] += int(new[:1] != old[:1])
        counts['new_truth_in_top25'] += int(a == 0 and b > 0)
        counts['truth_lost_from_top25'] += int(a > 0 and b == 0)
        before.append(a); after.append(b); ids.append(truth)
        bucket = strata['engine2_truth_present' if e_present else 'engine2_truth_absent']
        bucket[0].append(a); bucket[1].append(b); bucket[2].append(truth)
    return dict(molecules=len(truths), baseline_mrr=float(np.mean(before)),
                overlay_mrr=float(np.mean(after)), counts=dict(counts), tags=dict(tags),
                paired=paired_summary(before, after, ids),
                strata={k: paired_summary(*v) for k, v in strata.items()},
                can_observe_engine2_rank2_rescue=bool(counts['engine2_head_correct_below_rank2_or_absent']))


def panel_audit(directory, replay_current=False):
    directory = Path(directory)
    stage = directory / 'npx/stage_cache'
    load = lambda name: json.loads((stage / name).read_text(encoding='utf-8'))
    keys = load('metric_key.json')

    @lru_cache(maxsize=None)
    def key(s):
        return keys[s] if s in keys else NV.canonicalize_smiles_to_ik14(s)

    @lru_cache(maxsize=None)
    def identity(s):
        k = key(s)
        return (k, NV.heavy_atom_composition(s)) if k else None

    lab = pd.read_csv(stage / 'val_labels.csv', dtype={'molecule_id': str})
    predpath = stage / 'final_lists/production_c020.csv'
    pred = pd.read_csv(predpath, dtype={'molecule_id': str}, keep_default_na=False)
    if not lab.molecule_id.is_unique or not pred.molecule_id.is_unique:
        raise ValueError('Duplicate molecule IDs')
    truths = dict(zip(lab.molecule_id, map(key, lab.smiles)))
    if any(k is None for k in truths.values()):
        raise ValueError('Invalid truth identity')
    result = analyze_lists(dict(zip(pred.molecule_id, pred.smiles.str.split(';'))),
                           load('eng.json'), truths, key, identity)
    result.update(panel=directory.name, parent='saved production_c020',
                  list_sha256=digest(predpath), labels_sha256=digest(stage / 'val_labels.csv'),
                  engine_sha256=digest(stage / 'eng.json'),
                  limitation='Conditional on supplied upstream database/scores and exposed NPX; '
                             'not a paired end-to-end c025/c026 efficacy experiment. No model selection.')
    summary_path = directory / 'npx_summary/npx_result.json'
    health_path = directory / 'npx_summary/channel_health.json'
    if summary_path.exists() and health_path.exists():
        summary = json.loads(summary_path.read_text())
        health = json.loads(health_path.read_text())
        if summary.get('molecules') != len(lab) or not summary.get('healthy') or not health.get('healthy'):
            raise ValueError('Panel summary count/health does not match the audited stage')
        result['upstream_panel'] = dict(mask=summary.get('mask'), smoke=summary.get('smoke'),
                                      healthy=True, build=summary.get('build'),
                                      engine2_pool_complete=health.get('engine2_pool_complete'),
                                      summary_sha256=digest(summary_path), health_sha256=digest(health_path))
    if replay_current:
        import production_replay as PR
        data = PR.load_npx_stage(stage)
        # The generic replay adapter must reproduce the saved baseline first.
        reference, _, _ = PR.replay(data, 'c020')
        ref_lists = dict(zip(reference.molecule_id, reference.smiles))
        if ref_lists != dict(zip(pred.molecule_id, pred.smiles)):
            raise ValueError('Saved production replay parity failed')
        current, _, stats = PR.replay(data, 'c009', cells=current_base_cells())
        result['current_ranking'] = analyze_lists(
            dict(zip(current.molecule_id, current.smiles.str.split(';'))),
            load('eng.json'), truths, key, identity)
        result['current_ranking'].update(
            base_notebook_sha256=digest(CURRENT_BASE), saved_replay_equal=True,
            ranking='actual c025 cells versus same cells plus actual c026 overlay',
            short_lists=stats['short_lists'],
            limitation='Conditional on supplied upstream scores/database. Pool support does not establish '
                       'rank-2 rescue opportunities; independent evaluation remains required.')
    return result, set(truths.values())


def database_audit(database, contract):
    t0 = time.monotonic()
    lab = pd.read_csv(contract / 'val_labels.csv')
    manifest = pd.read_parquet(contract / 'query_manifest.parquet')
    expect = json.loads((contract / 'kernel_expect.json').read_text())
    if NV.manifest_digest(manifest) != expect['manifest_sha256']:
        raise ValueError('Contract manifest changed')
    keyfn = lru_cache(maxsize=None)(NV.canonicalize_smiles_to_ik14)
    label_keys = lab.smiles.map(keyfn)
    truth_keys = set(label_keys)
    if None in truth_keys or truth_keys != set(manifest.metric_key):
        raise ValueError('Labels and manifest identities disagree')
    manifest_map = manifest[['molecule_id', 'metric_key']].drop_duplicates()
    if (not lab.molecule_id.is_unique or not manifest_map.molecule_id.is_unique
            or dict(zip(lab.molecule_id.astype(str), label_keys)) !=
            dict(zip(manifest_map.molecule_id.astype(str), manifest_map.metric_key))):
        raise ValueError('Labels and manifest molecule mappings disagree')
    db = pd.read_parquet(database)
    finite = np.isfinite(pd.to_numeric(db.monoisotopic_mass, errors='coerce'))
    db = db.loc[finite].copy()
    # Membership needs one witness per identity, not every alias in the database.
    # Try stored-key/exact-SMILES hits first, but still VERIFY the official metric.
    # Then scan every remaining row whose composition can match an unresolved
    # identity. Removing a composition only after all its identities are found is
    # exact for this membership question, and avoids repeated tautomer enumeration.
    pending = {}
    for smi, key in zip(lab.smiles, label_keys):
        pending.setdefault(NV.heavy_atom_composition(smi), set()).add(key)
    priority = db.inchikey14.isin(set(lab.inchikey14)) | db.smiles.isin(set(lab.smiles))
    ordered = pd.concat([db.loc[priority], db.loc[~priority]])
    witnesses, stats = {}, dict(checked=0, unparsed=0, composition_hits=0, canonicalized=0)
    for row in ordered.itertuples(index=False):
        if not pending:
            break
        stats['checked'] += 1
        comp = NV.heavy_atom_composition(row.smiles)
        if comp is None:
            stats['unparsed'] += 1
            continue
        if comp not in pending:
            continue
        stats['composition_hits'] += 1
        stats['canonicalized'] += 1
        key = keyfn(row.smiles)
        if key in pending[comp]:
            witnesses[key] = str(row.source)
            pending[comp].remove(key)
            if not pending[comp]:
                del pending[comp]
    supported = set(witnesses)
    stored = set(db.inchikey14) & set(lab.inchikey14)
    by_source = dict(Counter(witnesses.values()))
    query = manifest.assign(supported=manifest.metric_key.isin(supported))
    by_adduct = {str(a): dict(molecules=int(g.metric_key.nunique()),
                              supported_molecules=int(g.loc[g.supported, 'metric_key'].nunique()))
                 for a, g in query.groupby('adduct')}
    return dict(database=str(database), database_sha256=digest(database),
                manifest_sha256=expect['manifest_sha256'], database_rows=len(finite),
                finite_mass_rows=len(db), npx_identities=len(truth_keys),
                stored_key_overlap=len(stored), official_metric_overlap=len(supported),
                supported_fraction=len(supported) / len(truth_keys),
                support_witness_rows=len(witnesses), by_first_witness_source=by_source, by_adduct=by_adduct,
                scan_stats=stats, seconds=round(time.monotonic() - t0, 2),
                interpretation='Potential BIO support only. No engine run, no recall or MRR claim. '
                               'One verified witness per identity; source counts assign the first witness, '
                               'not all overlapping memberships. COCONUT merge and mass-window behavior '
                               'still require kernel audit.')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path)
    parser.add_argument('--contract', type=Path, default=ROOT / 'reports/val/npx_contract')
    parser.add_argument('--panel', type=Path, action='append', default=[])
    parser.add_argument('--replay-current', action='store_true',
                        help='Also replay actual c025/c026 ranking cells, after saved c020 parity check')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(argv)
    assert rdkit_version == '2026.03.3', 'Pinned metric required'
    RDLogger.DisableLog('rdApp.*')
    report = dict(rdkit=rdkit_version, overlay_sha256=digest(OVERLAY), training_authorized=False,
                  submission_authorized=False, panels=[])
    if args.database:
        report['database'] = database_audit(args.database, args.contract)
        print('Database coverage complete:', report['database']['official_metric_overlap'], flush=True)
    identities = set()
    for p in args.panel:
        result, keys = panel_audit(p, args.replay_current)
        report['panels'].append(result)
        identities.update(keys)
        print('Panel complete:', p.name, result['paired'], flush=True)
    report['panel_query_instances'] = sum(p['molecules'] for p in report['panels'])
    report['panel_unique_identities'] = len(identities)
    report['pooling_note'] = 'No pooled efficacy estimate: masks reuse identities and hidden class weights are unknown.'
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
