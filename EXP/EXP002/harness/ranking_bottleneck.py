"""Aggregate candidate-recall and final-ranking headroom; oracle diagnostics, not predictions.

Labels stay local. Oracle numbers are upper bounds, never validation gains or
submission evidence. Supports corrected NPX dumps and explicitly marked old caches.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import production_replay as PR


def rank(items, truth, key):
    if truth is None:
        raise ValueError('Missing truth metric key')
    return next((i for i, s in enumerate(items, 1) if key(s) == truth), 0)


def diagnose(data):
    sub, pc, stats = PR.replay(data, 'c020')
    final = dict(zip(sub.molecule_id, sub.smiles.str.split(';')))
    ranks = {c: [] for c in ('base', 'engine2', 'pubchem', 'dreams', 'final')}
    missed, lost, recoverable, pc_only, pc_only_missed = 0, 0, 0, 0, 0
    for m, row in data['lab'].iterrows():
        truth = data['key'](row.smiles)
        lists = dict(base=data['base'].get(m, [[]])[0],
                     engine2=data['eng'].get(m, {}).get('smiles', []),
                     pubchem=pc.get(m, []), dreams=data.get('dreams', {}).get(m, []),
                     final=final.get(m, [])[:25])
        r = {c: rank(items, truth, data['key']) for c, items in lists.items()}
        for c in ranks:
            ranks[c].append(r[c])
        available = any(r[c] for c in ('base', 'engine2', 'pubchem', 'dreams'))
        missed += not available
        lost += available and r['final'] == 0
        recoverable += available and r['final'] != 1
        only_pc = r['pubchem'] > 0 and not any(r[c] for c in ('base', 'engine2', 'dreams'))
        pc_only += only_pc
        pc_only_missed += only_pc and r['final'] == 0
    n = len(data['lab'])
    channels = {}
    for c, values in ranks.items():
        a = np.asarray(values)
        channels[c] = dict(recall=int((a > 0).sum()) / n, top1=int((a == 1).sum()) / n,
                           mrr25=float(sum(1 / r for r in values if 0 < r <= 25) / n))
    oracle = 1 - missed / n
    return dict(molecules=n, smoke=data['meta'].get('smoke'), channels=channels,
                missing_from_all_channels=missed, available_but_lost_from_final25=lost,
                available_but_not_rank1=recoverable, pubchem_only_truths=pc_only,
                pubchem_only_lost_from_final25=pc_only_missed,
                oracle_union_mrr_ceiling=oracle, oracle_ranking_headroom=oracle-channels['final']['mrr25'],
                merge=stats['merge'], qualification='Oracle diagnosis only, uses labels. No deployable gain measured.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dir', type=Path, action='append', default=[])
    ap.add_argument('--old-caches', action='store_true')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    result = {}
    for d in args.dir:
        result[d.name] = diagnose(PR.load_npx_stage(d / 'npx/stage_cache'))
    if args.old_caches:
        for mask, stage in PR.DEFAULTS.items():
            result['old_' + mask] = diagnose(PR.load_stage(stage, drop=mask == 'dbdrop'))
            result['old_' + mask]['limitation'] = 'Old unpaired HOLD caches; upstream settings differ from production. Not NPX.'
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
