"""Read expA212 once, with baseline parity and explicit cached-lineage limits."""
from __future__ import annotations

import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'EXP/EXP002/harness'))
from npx_validation import canonicalize_smiles_to_ik14


@lru_cache(maxsize=None)
def key(smiles):
    if smiles is None or not isinstance(smiles, str) or not smiles:
        return None
    return canonicalize_smiles_to_ik14(smiles)


def reciprocal(candidates, truth):
    if not truth:
        raise ValueError('Missing truth key')
    return next((1 / i for i, s in enumerate(candidates[:25], 1) if key(s) == truth), 0.)


def put(candidates, smiles, position=0):
    if not smiles or smiles in candidates[:position + 1]:
        return list(candidates)
    rest = [s for s in candidates if s != smiles]
    return (rest[:position] + [smiles] + rest[position:])[:25]


def collapse_metric_rows(frame, labels):
    """Group *before* applying an AB block; best entropy is selected independently."""
    frame = frame.copy()
    frame['metric_key'] = frame.truth_smiles.map(key)
    if frame.metric_key.isna().any():
        raise ValueError('Invalid metric identity')
    mapping = labels.set_index('metric_key').molecule_id.to_dict()
    result = []
    for metric, group in frame.groupby('metric_key', sort=True):
        rec = {'metric_key': metric, 'molecule_id': mapping.get(metric)}
        for channel in ['AB', 'ENT']:
            # mergesort makes equal-score tie handling stable and label-independent.
            row = group.sort_values(channel + '_score', ascending=False, kind='stable').iloc[0]
            for col in ['score', 'npk', 'smiles', 'src']:
                rec[channel + '_' + col] = row[channel + '_' + col]
        result.append(rec)
    out = pd.DataFrame(result)
    if out.molecule_id.isna().any() or len(out) != len(labels) or set(out.molecule_id) != set(labels.molecule_id):
        raise ValueError('NPX panel is incomplete or mismatched')
    return out


def baseline_parity(actual, old):
    if actual.mid.duplicated().any() or old.mid.duplicated().any() or set(actual.mid) != set(old.mid):
        return {'pass': False, 'reason': 'Raw query identities differ'}
    old = old.set_index('mid').loc[actual.mid]
    delta = np.abs(actual.AB_score.to_numpy() - old.AB_cos.to_numpy())
    refs = actual.AB_smiles.fillna('').to_numpy() == old.AB_smiles.fillna('').to_numpy()
    return {'pass': bool(np.all(delta <= 1e-9) and refs.all()),
            'max_score_difference': float(delta.max()), 'different_references': int((~refs).sum()),
            'compared_raw_molecules': len(actual)}


def boot(delta):
    delta = np.asarray(delta, dtype=float)
    if len(delta) != 250 or not np.isfinite(delta).all():
        raise ValueError('Bootstrap requires all 250 finite molecule deltas')
    rng = np.random.default_rng(212)
    means = delta[rng.integers(0, len(delta), (10000, len(delta)))].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def replay(np_rows, panel_dir, band=False):
    lists = pd.read_csv(panel_dir / 'submission.csv').set_index('molecule_id').smiles
    bases = json.loads((panel_dir / 'npx/stage_cache/base.json').read_text())
    if len(lists) != 250 or set(lists.index) != set(np_rows.molecule_id):
        raise ValueError('Missing full 250-molecule final lists')
    b, a, fires, protected = [], [], 0, 0
    for r in np_rows.itertuples(index=False):
        current = [s for s in str(lists[r.molecule_id]).split(';') if s][:25]
        if r.molecule_id not in bases:
            raise ValueError('Missing library protection evidence')
        libmax = float(bases[r.molecule_id][2])
        if not np.isfinite(libmax):
            raise ValueError('Non-finite library protection evidence')
        eligible = r.AB_score < .8 and r.ENT_score >= .9 and bool(r.ENT_smiles)
        base = current
        if libmax < .9:
            if r.AB_score >= .8 and r.AB_smiles:
                base = put(base, r.AB_smiles)
            elif band and r.AB_score >= .7 and r.AB_smiles:
                base = put(base, r.AB_smiles, 1)
        arm = put(base, r.ENT_smiles) if eligible and libmax < .9 else base
        fires += int(eligible and libmax < .9)
        protected += int(eligible and libmax >= .9)
        b.append(reciprocal(base, r.metric_key))
        a.append(reciprocal(arm, r.metric_key))
    b, a = np.asarray(b), np.asarray(a)
    delta = a - b
    return {'n': len(b), 'base_mrr25': float(b.mean()), 'arm_mrr25': float(a.mean()),
            'delta': float(delta.mean()), 'ci95': boot(delta), 'fires': fires,
            'protected': protected, 'wins': int((delta > 0).sum()), 'losses': int((delta < 0).sum()),
            'rank1_wins': int(((a == 1) & (b < 1)).sum()), 'rank1_losses': int(((b == 1) & (a < 1)).sum())}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT, help='Checkout holding the frozen manifests and cached lists')
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    root = args.root
    run = json.loads((args.run / 'run.json').read_text())
    if not run.get('complete'):
        raise ValueError('No partial experiment reading')
    frame = pd.read_parquet(args.run / 'matches.parquet')
    old = pd.read_parquet(root / 'reports/val/expA210/extlib210_matches.parquet')
    parity = baseline_parity(frame, old)
    if not parity['pass']:
        out = {'verdict': 'NO_READING', 'baseline_parity': parity, 'submit_eligible': False}
    else:
        labels = pd.read_csv(root / 'reports/val/npx_contract/val_labels.csv')
        if len(labels) != 250 or labels.metric_key.duplicated().any():
            raise ValueError('NPX manifest invalid')
        # The frozen manifest's IDs were assigned using the historical no-strip
        # key. Preserve every ID and query; score using the actual official metric.
        # A changed key string is not a changed molecule or a split modification.
        historical_keys = labels.metric_key.copy()
        labels['metric_key'] = labels.smiles.map(key)
        if labels.metric_key.isna().any() or labels.metric_key.duplicated().any():
            raise ValueError('Official metric would merge frozen identities: manual audit required')
        changed_keys = int((historical_keys != labels.metric_key).sum())
        np_rows = collapse_metric_rows(frame[frame.panel == 'N'], labels)
        hold = frame[frame.panel == 'H'].copy()
        if len(hold) != 1200:
            raise ValueError('HOLD panel incomplete')
        hold['metric_key'] = hold.truth_smiles.map(key)
        if hold.metric_key.nunique() != 1200:
            raise ValueError('HOLD metric identities are not unique')
        fallback = lambda d: d[(d.AB_score < .8) & (d.ENT_score >= .9) & d.ENT_smiles.notna()]
        hf, nf = fallback(hold), fallback(np_rows)
        hcorrect = int((hf.ENT_smiles.map(key) == hf.metric_key).sum())
        ncorrect = int((nf.ENT_smiles.map(key) == nf.metric_key).sum())
        db = replay(np_rows, root / 'reports/val/enveda-exp002-npx-dbdrop-full')
        lib = replay(np_rows, root / 'reports/val/enveda-exp002-npx-lib-full')
        band = replay(np_rows, root / 'reports/val/enveda-exp002-npx-dbdrop-full', band=True)
        gates = {'baseline_parity': True,
                 'H_false_fires': len(hf) - hcorrect <= 6,
                 'N_precision': len(nf) > 0 and ncorrect / len(nf) >= .9,
                 'dbdrop_gain': db['delta'] > 0 and db['ci95'][0] > 0,
                 'lib_guard': lib['delta'] >= -.002,
                 'runtime': run['seconds'] <= 1800}
        out = {'verdict': 'DISCOVERY_PASS' if all(gates.values()) else 'FAIL',
               'gates': gates, 'baseline_parity': parity, 'H_fires': len(hf),
               'H_correct': hcorrect, 'H_false': len(hf) - hcorrect, 'H_n': len(hold),
               'N_fires': len(nf), 'N_correct': ncorrect,
               'N_precision': ncorrect / len(nf) if len(nf) else None,
               'N_n': len(np_rows), 'metric': 'official_stereo_stripped_tautomer_inchikey14',
               'manifest_key_strings_changed': changed_keys,
               'baseline_AB_fires': {'H': int((hold.AB_score >= .8).sum()),
                                      'N': int((np_rows.AB_score >= .8).sum())},
               'dbdrop_c020_plus_AB': db, 'lib_c020_plus_AB': lib,
               'reported_dbdrop_c020_plus_AB_band': band, 'seconds': run['seconds'],
               'submit_eligible': False,
               'limitation': 'Cached child-020 lineage; no child-098 matched replay or full nospec. Not a public score.'}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2), encoding='utf-8')
    print(json.dumps(out, indent=2))
    return 0 if out['verdict'] == 'DISCOVERY_PASS' else (1 if out['verdict'] == 'FAIL' else 2)


if __name__ == '__main__':
    raise SystemExit(main())
