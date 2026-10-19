"""Validate a paired NPX panel before interpreting gains. Never authorizes a submit.

Runs CPU replay equality afresh; prints aggregate results only. Exposed pretrained
channels remain diagnostic even when this integrity gate passes. No mask averaging.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

import npx_equality as EQ
import npx_validation as NV


def digest_labels(path):
    labels = pd.read_csv(path, dtype=str)
    if labels.molecule_id.duplicated().any() or labels[['molecule_id', 'smiles']].isna().any().any():
        raise ValueError('invalid labels')
    rows = labels[['molecule_id', 'smiles']].sort_values('molecule_id').to_csv(index=False)
    return len(labels), hashlib.sha256(rows.encode()).hexdigest()


def assess(records, expected_digest, smoke=False):
    errors, seen, populations = [], set(), set()
    for r in records:
        mask = r['result']['mask']
        if mask not in NV.MASKS or mask in seen:
            errors.append('missing, unknown or duplicate mask')
        seen.add(mask)
        prefix = f'{mask}: '
        result, health, purge, eq = (r[k] for k in ('result', 'health', 'purge', 'equality'))
        n, label_digest = r['labels']
        populations.add((n, label_digest))
        query = purge.get('query', {})
        checks = {
            'query manifest mismatch': query.get('manifest_sha256') == expected_digest,
            'wrong population size': n == (NV.SMOKE_N if smoke else 250),
            'smoke/full mode mismatch': result.get('smoke') is smoke and purge.get('smoke') is smoke,
            'inconsistent mask': purge.get('mask') == mask and eq.get('mask') == mask,
            'inconsistent molecule count': result.get('molecules') == n == health.get('molecules') == query.get('query_molecules'),
            'unhealthy run': result.get('healthy') is True and health.get('healthy') is True,
            'local replay differs': eq.get('all_equal') is True and eq.get('cells_match_kernel') is True,
            'soft failures': not health.get('soft_assert_failures', {'missing': 1}),
            'short final lists': health.get('short_final_lists') == 0,
            'engine2 incomplete': health.get('engine2_covered') == n,
            'purge violations': not any(health.get('dbdrop_purge_violations', {}).values()),
        }
        if mask == 'dbdrop':
            checks['missing dbdrop audit'] = set(health.get('dbdrop_purge_violations', {})) == {'base_pool', 'engine2', 'dreams_tail'}
        for channel in ('ice', 'gl', 'e1'):
            meta = health.get(channel + '_meta', {})
            checks[channel + ' scoring failure'] = meta.get('status') == 'ok' and meta.get('errors') == 0
        errors.extend(prefix + name for name, passed in checks.items() if not passed)
    if seen != set(NV.MASKS):
        errors.append('all three masks required')
    if len(populations) != 1:
        errors.append('mask label populations differ')
    return dict(integrity_pass=not errors, mode='smoke' if smoke else 'full', errors=errors,
                submission_authorized=False,
                qualification='Integrity only. Exposed channels remain diagnostic; smoke cannot establish gains. '
                              'Review each mask separately, plus independent HOLD-180 evidence and submit_gate.py.',
                masks={r['result']['mask']: dict(scores=r['equality'].get('scores', {}),
                    paired=r['equality'].get('paired', {}),
                    exposed_channels=r['result'].get('exposed_channels', [])) for r in records})


def main(argv=None):
    root = Path(__file__).resolve().parents[3]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--dir', type=Path, action='append', required=True)
    ap.add_argument('--smoke', action='store_true')
    ap.add_argument('--expect', type=Path, default=root / 'reports/val/npx_contract/kernel_expect.json')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args(argv)
    records, failures = [], []
    for d in args.dir:
        try:
            load = lambda name: json.loads((d / 'npx_summary' / name).read_text(encoding='utf-8'))
            records.append(dict(result=load('npx_result.json'), health=load('channel_health.json'),
                                purge=load('purge_audit.json'), equality=EQ.check_dir(d),
                                labels=digest_labels(d / 'npx/stage_cache/val_labels.csv')))
        except Exception as exc:
            failures.append(dict(directory=d.name, error=NV.safe_error(exc)))
    expected = json.loads(args.expect.read_text(encoding='utf-8'))['manifest_sha256']
    result = assess(records, expected, args.smoke)
    if failures:
        result.update(integrity_pass=False, load_failures=failures)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))
    return 0 if result['integrity_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
