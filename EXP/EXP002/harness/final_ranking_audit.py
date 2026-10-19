"""Trace production ranking stages and export candidate groups without truth injection.

No model fitting, thresholds, GPU use, submission, or split changes. Only aggregate
diagnostics reach stdout/JSON. Optional parquet rows contain local-only structures
and labels and must never be pasted into an LLM. NPX is diagnostic, not training.
"""
from __future__ import annotations

import argparse
from collections import Counter
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import time

import numpy as np
import pandas as pd
from rdkit import Chem, RDLogger
from rdkit.Chem import rdMolDescriptors

import production_replay as PR
import npx_validation as NV


@lru_cache(maxsize=150000)
def formula(smiles):
    mol = Chem.MolFromSmiles(smiles)
    return rdMolDescriptors.CalcMolFormula(mol) if mol is not None else None


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def unique(items, key):
    seen, result = set(), []
    for s in items:
        k = key(s)
        if k and k not in seen:
            seen.add(k)
            result.append(s)
    return result


def rr(items, truth, key):
    if not truth:
        raise ValueError('Invalid truth metric identity')
    return next((1 / r for r, s in enumerate(items[:25], 1) if key(s) == truth), 0.0)


def transition(before, after, truth, key):
    a = np.array([rr(before.get(m, []), t, key) for m, t in truth.items()])
    b = np.array([rr(after.get(m, []), t, key) for m, t in truth.items()])
    return dict(n=len(a), mrr=float(b.mean()), top1=float((b == 1).mean()),
                hit25=float((b > 0).mean()), delta=float((b - a).mean()),
                wins=int((b > a).sum()), losses=int((b < a).sum()),
                correct_heads_lost=int(((a == 1) & (b != 1)).sum()),
                correct_heads_gained=int(((a != 1) & (b == 1)).sum()))


def candidate_features(data, mid, final):
    """Label-blind selection: fixed source prefixes, then metric deduplication.

    No label/NPX mask, molecule count, shortened-list count, or truth-dependent
    candidate inclusion is used as a feature. Missing forward scores stay NaN.
    Presence flags describe candidate provenance, not an oracle pool-membership flag.
    """
    key = data['key']
    b = data['base'].get(mid, [[], [], 0., [], []])
    e = data['eng'].get(mid, {})
    p = data['pc'].get(mid, {})
    channels = dict(base=list(b[0])[:60], engine2=list(e.get('smiles', []))[:80],
                    pubchem=list(p.get('pc', []))[:25], final=list(final)[:25])
    union = unique([s for values in channels.values() for s in values], key)
    indexes = {c: {key(s): i for i, s in reversed(list(enumerate(items, 1)))}
               for c, items in channels.items()}
    generated = {key(s) for s, f in zip(b[0][:60], b[4][:60]) if str(f).endswith('|gen')}
    rows = []
    for s in union:
        k = key(s)
        row = dict(molecule_id=mid, candidate_key=k, smiles=s)
        row['base_generated'] = int(k in generated)
        for c, items in channels.items():
            rank = indexes[c].get(k, 0)
            row[c + '_rr'] = 1. / rank if rank else 0.
            row[c + '_present'] = int(bool(rank))
            row[c + '_head_formula_match'] = int(bool(items) and formula(s) == formula(items[0]))
        for c in ('ice', 'gl', 'e1'):
            scores = data[c].get(mid, {})
            v = scores.get(s)
            # Exact spelling lookup deliberately matches production; never invent an alias score.
            row[c + '_score'] = float(v) if finite(v) else np.nan
            row[c + '_missing'] = int(not finite(v))
        row['lib_max'] = float(b[2])
        rows.append(row)
    return rows


def diagnose(data, snapshots, final, make_formula=formula):
    key = data['key']
    truth = {m: key(s) for m, s in data['lab'].smiles.items()}
    if any(not k for k in truth.values()):
        raise ValueError('Invalid truth metric identity')
    stages, last = {}, {m: list(v[0]) for m, v in data['base'].items()}
    for name, values in snapshots.items():
        if name.startswith('pc_'):
            continue
        stages[name] = transition(last, values, truth, key)
        last = values
    buckets = Counter()
    forward = {c: Counter() for c in ('ice', 'gl', 'e1')}
    all_rows, groups = [], []
    short = Counter()
    for mid, t in truth.items():
        items = final.get(mid, [])[:25]
        rows = candidate_features(data, mid, items)
        found = [s for s in items if key(s) == t]
        true_form = make_formula(data['lab'].loc[mid, 'smiles'])
        if not rows or t not in {r['candidate_key'] for r in rows}:
            bucket = 'absent_from_export_union'
        elif not found:
            bucket = 'available_but_outside_final25'
        elif key(items[0]) == t:
            bucket = 'correct_head'
        elif true_form and make_formula(items[0]) == true_form:
            bucket = 'same_formula_wrong_head'
        else:
            bucket = 'different_formula_wrong_head'
        buckets[bucket] += 1
        if len(items) < 25:
            short['lists'] += 1
            short['truth_present'] += bool(found)
            short['unused_unique_union_candidates'] += len({r['candidate_key'] for r in rows} - {key(s) for s in items})
        for c in forward:
            scores = data[c].get(mid, {})
            coverage = [finite(scores.get(s)) for s in items]
            forward[c]['final_candidates'] += len(items)
            forward[c]['final_scored'] += sum(coverage)
            forward[c]['heads_scored'] += bool(coverage and coverage[0])
            forward[c]['truths_in_final25'] += bool(found)
            forward[c]['truths_scored_in_final25'] += bool(found and finite(scores.get(found[0])))
            if found and key(items[0]) != t:
                forward[c]['ranking_errors'] += 1
                forward[c]['both_head_and_truth_scored_on_errors'] += bool(coverage[0] and finite(scores.get(found[0])))
        # Labels are attached only AFTER the candidate union and features exist.
        for row in rows:
            row['target'] = int(row['candidate_key'] == t)
        all_rows.extend(rows)
        groups.append(dict(molecule_id=mid, truth_key=t, candidate_rows=len(rows),
                           positives=sum(r['target'] for r in rows), final_rr=rr(items, t, key)))
    n = len(truth)
    result = dict(molecules=n, stages=stages, error_buckets=dict(buckets),
                  forward_coverage={c: dict(v) for c, v in forward.items()}, short_lists=dict(short),
                  candidate_rows=len(all_rows), zero_positive_groups=sum(g['positives'] == 0 for g in groups),
                  union_recall=sum(g['positives'] > 0 for g in groups) / n,
                  interpretation='Error buckets and oracle recall are diagnosis, not deployable gains. '
                                 'NPX exposures and synthetic masks prohibit claiming unseen-test accuracy.')
    return result, all_rows, groups


def run(directory, export=None):
    directory = Path(directory).resolve()
    if (directory / 'npx/stage_cache').is_dir():
        data = PR.load_npx_stage(directory / 'npx/stage_cache')
        kind = 'organizer_NPX_diagnostic'
    else:
        data = PR.load_stage(directory / 'stage_cache', drop='dbdrop' in directory.name)
        kind = 'legacy_conditional_cache_upstream_mismatch'
    snapshots = {}
    def observe(stage, ns):
        if stage.startswith('pc_'):
            snapshots[stage] = {m: list(p.get('pc', [])) for m, p in ns['PC'].items()}
        else:
            frame = pd.read_csv('submission.csv', dtype={'molecule_id': str})
            snapshots[stage] = dict(zip(frame.molecule_id, frame.smiles.fillna('').str.split(';')))
    start = time.perf_counter()
    sub, _, _ = PR.replay(data, 'c020', observer=observe)
    final = dict(zip(sub.molecule_id, sub.smiles.str.split(';')))
    result, rows, groups = diagnose(data, snapshots, final)
    result.update(directory=directory.name, panel_kind=kind, mask=data['meta'].get('mask'),
                  smoke=data['meta'].get('smoke'), seconds=round(time.perf_counter() - start, 2))
    saved = data['stage'] / 'final_lists/production_c020.csv'
    if saved.exists():
        result['matches_saved_production'] = NV.compare_lists(final, NV.read_lists(saved))['identical']
        if not result['matches_saved_production']:
            raise ValueError('Instrumented replay differs from saved production')
    result['ranking_cells_sha256'] = hashlib.sha256(json.dumps(PR.source_cells(), sort_keys=True).encode()).hexdigest()
    if export:
        path = Path(export).resolve() / directory.name
        path.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_parquet(path / 'candidates.parquet', index=False)
        pd.DataFrame(groups).to_parquet(path / 'groups.parquet', index=False)
        features = [k for k in rows[0] if k not in {'molecule_id', 'candidate_key', 'smiles', 'target'}] if rows else []
        manifest = dict(panel_kind=kind, training_authorized=False, features=features,
                        group_key='truth_key (metric identity), across ALL masks and source datasets',
                        label='target', zero_positive_groups_retained=True, truth_injection=False,
                        selection='base60 + engine2_80 + pubchem25 + final25, metric dedup; no label-dependent extension',
                        files={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in path.glob('*.parquet')})
        (path / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dir', type=Path, action='append', required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--export', type=Path)
    args = ap.parse_args(argv)
    RDLogger.DisableLog('rdApp.*')
    results = []
    for directory in args.dir:
        results.append(run(directory, args.export))
        print(json.dumps(results[-1]), flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
