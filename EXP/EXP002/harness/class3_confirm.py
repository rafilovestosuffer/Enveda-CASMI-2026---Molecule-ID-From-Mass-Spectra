"""Evaluate a completed full class3_validation kernel; no submit or queue mutations.

Primary frozen rule: generated rank-2 insertion must improve vs c028 with paired
95% CI lower > 0 on the complete 244-query second cohort. Rank-1 lock is diagnostic.
Existing library/nospece2 safeguards remain required separately.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

import npx_validation as NV
import production_replay as PR
import c027_stack_study as S
import gen_study as G
import gen_cfg_study as GC

ROOT = Path(__file__).resolve().parents[3]


def require_full_panel(result, health, parity, expected_n=244):
    checks = dict(full=result.get('smoke') is False, cohort=result.get('molecules') == expected_n,
                  mask=result.get('mask') == 'class3', healthy=result.get('healthy') is True,
                  health=health.get('healthy') is True, mask_active=health.get('class3_mask_active') is True,
                  no_pc_truth=health.get('class3_pubchem_truth_violations') == 0,
                  all_database_routes=(isinstance(health.get('class3_database_violations'), dict)
                                       and set(health['class3_database_violations']) ==
                                       {'base_pool', 'engine2', 'pubchem', 'dreams_tail', 'missing_metric_keys', 'malformed_base'}
                                       and all(v == 0 for v in health['class3_database_violations'].values())),
                  parity=parity.get('c020', {}).get('identical') is True)
    if not all(checks.values()):
        raise ValueError('Class-3 panel not ready: ' + ','.join(k for k, v in checks.items() if not v))


def prepare_frag(data, queries, frag):
    by = {str(m): g for m, g in queries.groupby('molecule_id', sort=False)}
    if set(by) != set(map(str, data['lab'].index)):
        raise ValueError('Saved query IDs do not match stage labels')
    scores, cache = {}, {}
    for mid in sorted(S.gap_ids(data)):
        candidates = list(dict.fromkeys(list(data['base'].get(mid, [[]])[0])
                          + list((data['pc'].get(mid) or {}).get('pc', []))
                          + list((data['eng'].get(mid) or {}).get('smiles', []))))
        candidates = [s for s in candidates if s and s != 'CCO']
        spectra = [dict(mz=np.asarray(r.ms2_mzs, np.float64), it=np.asarray(r.ms2_normalized_intensities, np.float64),
                        adduct=r.adduct, prec=float(r.precursor_mz), mode=1 if r.ionization_mode == 'positive' else -1)
                   for r in by[mid].itertuples()][:16]
        values = frag.score_molecule(spectra, candidates, cache=cache)
        scores[mid] = {s: None if v is None else float(v) for s, v in zip(candidates, values)}
    return scores


def checked_panel(name, expected_n=244):
    if not name or name in ('.', '..') or '/' in name or '\\' in name:
        raise ValueError('--panel must be a single folder name under reports/val')
    panel = S.VAL / name
    summary = panel / 'npx_summary'
    result, health, parity = [json.loads((summary / f'{n}.json').read_text()) for n in
                              ('npx_result', 'channel_health', 'parity')]
    require_full_panel(result, health, parity, expected_n)
    stage = panel / 'npx/stage_cache'
    data = PR.load_npx_stage(stage)
    saved = NV.read_lists(stage / 'final_lists/production_c020.csv')
    sub, _, _ = PR.replay(data, 'c020', PR.source_cells())
    current = dict(zip(sub.molecule_id.astype(str), sub.smiles.str.split(';')))
    local_parity = NV.compare_lists(saved, current)
    if not local_parity['identical']:
        raise ValueError('Current replay differs from saved kernel ranking')
    keys = {data['key'](s) for s in data['lab'].smiles}
    if len(data['lab']) != expected_n or len(keys) != expected_n or None in keys or not data['lab'].index.is_unique:
        raise ValueError(f'Expected {expected_n} unique official identities')
    query_hash = hashlib.sha256((stage / 'class3_queries.parquet').read_bytes()).hexdigest()
    if data['meta'].get('class3_queries_sha256') != query_hash:
        raise ValueError('Saved queries do not match kernel provenance')
    return data, health, local_parity, query_hash


def require_pair(a, x, query_a, query_x):
    """A genuine paired inference comparison; never splice unscored new candidates into a cache."""
    if query_a != query_x or list(a['lab'].index) != list(x['lab'].index):
        raise ValueError('Paired class-3 queries differ')
    if [a['key'](s) for s in a['lab'].smiles] != [x['key'](s) for s in x['lab'].smiles]:
        raise ValueError('Paired class-3 labels differ')
    fields = ('parent_sha256', 'cells_sha256', 'npx_validation.py_sha256', 'production_replay.py_sha256',
              'class3_module_sha256', 'cohort_labels_sha256', 'class3_contract_sha256', 'fpnet_split_sha256',
              'dataset_sources', 'bio_dataset', 'ICE_BUDGET', 'GL_BUDGET', 'E1_BUDGET',
              'engine1_fpnet', 'pc_models', 'PC_JOIN_N')
    if any(k not in a['meta'] or k not in x['meta'] or a['meta'][k] != x['meta'][k] for k in fields):
        raise ValueError('Paired class-3 source/model/budget provenance differs or is incomplete')
    if not a['meta']['dataset_sources'] or a['meta']['PC_JOIN_N'] != 0:
        raise ValueError('Missing datasets or legacy PC-join panel')
    if a['meta'].get('gencfg') is not None or x['meta'].get('gencfg') not in {'B', 'C', 'D', 'F', 'G'}:
        raise ValueError('Expected baseline generator A vs one independently selected generator config')


def panel_frag(data, panel_name, frag):
    stage = data['stage']
    queries = pd.read_parquet(stage / 'class3_queries.parquet')
    scores = prepare_frag(data, queries, frag)
    dest = S.CACHE / f'frag_all_{panel_name}.json'
    dest.write_text(json.dumps(scores), encoding='utf-8')
    return dest


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--panel', required=True, help='Downloaded kernel folder name under reports/val')
    ap.add_argument('--reference', help='Baseline A full class-3 panel for a paired generator-config comparison')
    ap.add_argument('--out', type=Path, default=ROOT / 'reports/val/codex_class3_confirm.json')
    args = ap.parse_args()
    data, health, local_parity, query_hash = checked_panel(args.panel)
    # Isolate generated sources, cache files and counter paths from Claude's live studies.
    S.CACHE = ROOT / 'tmp/codex_class3_replay'
    frag, frag_hash = S.frag_module()
    if args.reference:
        reference, ref_health, ref_parity, ref_query = checked_panel(args.reference)
        require_pair(reference, data, ref_query, query_hash)
        fa = panel_frag(reference, args.reference, frag)
        fx = panel_frag(data, args.panel, frag)
        study = GC.compare('hold-class3', reference, fa, data, fx, 'codex-confirm')
        primary = study['c029']
        primary_name = 'One NPX-selected generator config vs A, both on c029'
    else:
        if data['meta'].get('gencfg') is not None:
            raise ValueError('Generator config confirmation requires a baseline --reference')
        panel_frag(data, args.panel, frag)
        study = G.run('hold-class3', args.panel, False)
        primary = study['e1all_lock+genr2_vs_e1all_lock']
        primary_name = 'c029 generated rank-2 insertion vs c028'
    out = dict(scope='Second population class-3 diagnostic; no fully unseen-model claim', panel=args.panel,
               primary=primary_name, primary_pass=primary['ci'][0] > 0,
               no_autoqueue=True, local_c020_parity=local_parity, study=study, frag_sha256=frag_hash,
               code_sha256={Path(m.__file__).name: hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest()
                            for m in (NV, PR, S, G, GC)}, health=health, query_sha256=query_hash)
    if args.reference:
        out.update(reference=args.reference, reference_health=ref_health, reference_parity=ref_parity)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2), encoding='utf-8')
    print(json.dumps(dict(primary_pass=out['primary_pass'], primary=primary, molecules=len(data['lab']),
                          prerequisite='Existing class-1 and nospece2 safeguards still required'), indent=2))


if __name__ == '__main__':
    main()
