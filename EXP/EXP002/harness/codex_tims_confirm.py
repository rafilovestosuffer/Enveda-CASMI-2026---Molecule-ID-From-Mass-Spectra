"""Strict paired confirmation for the preregistered 250-identity timsTOF population."""
import argparse
import json
from pathlib import Path

import numpy as np
import class3_confirm as C
import codex_tims_contract as T


def primary(a, x):
    if len(a) != 250 or len(x) != 250 or not np.isfinite(a).all() or not np.isfinite(x).all():
        raise ValueError('Expected finite reciprocal ranks for all 250 identities')
    delta = np.asarray(x) - np.asarray(a)
    rng = np.random.default_rng(20261017)
    means = np.array([rng.choice(delta, len(delta), replace=True).mean() for _ in range(10000)])
    ci = np.quantile(means, [.025, .975]).tolist()
    return dict(delta=float(delta.mean()), ci95=ci, wins=int((delta > 0).sum()),
                losses=int((delta < 0).sum()), primary_pass=ci[0] > 0,
                n=250, bootstrap_replicates=10000, seed=20261017)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--reference', required=True)
    ap.add_argument('--panel', required=True)
    ap.add_argument('--out', type=Path, default=T.ROOT / 'reports/val/codex_tims_confirm.json')
    args = ap.parse_args()
    a, ha, pa, qa = C.checked_panel(args.reference, 250)
    x, hx, px, qx = C.checked_panel(args.panel, 250)
    C.require_pair(a, x, qa, qx)
    if any(len(s.split('/')) != 3 or not s.split('/')[-1].isdigit()
           for s in a['meta']['dataset_sources']):
        raise ValueError('Immutable dataset version pins are required')
    audit = json.loads((T.ROOT / 'reports/val/codex_class3_tims_contract/audit.json').read_text())
    cohort = json.loads((T.ROOT / 'reports/val/codex_class3_tims_contract/cohort.json').read_text())
    if (a['meta'].get('population') != 'HOLD-250-tims; NPX/HOLD244-disjoint'
            or x['meta'].get('population') != a['meta']['population']
            or x['meta'].get('gencfg') != 'D'
            or set(a['key'](s) for s in a['lab'].smiles) != set(cohort['official_keys'])
            or a['meta'].get('tims_contract_query_sha256') != audit['files_sha256']['class3_queries.parquet']
            or x['meta'].get('tims_contract_query_sha256') != a['meta']['tims_contract_query_sha256']):
        raise ValueError('Wrong timsTOF population/config/provenance')
    C.S.CACHE = T.ROOT / 'tmp/codex_tims_replay'
    frag, frag_hash = C.S.frag_module()
    fa, fx = C.panel_frag(a, args.reference, frag), C.panel_frag(x, args.panel, frag)
    ra = C.GC.stack_rr(a, fa, 'timsA', 'e1all_lock', 'r2')
    rx = C.GC.stack_rr(x, fx, 'timsD', 'e1all_lock', 'r2')
    outcome = primary(ra, rx)
    result = dict(primary=outcome, scope='D versus A on c029; independent generator confirmation only',
                  no_autoqueue=True, reference=args.reference, panel=args.panel,
                  health=[ha, hx], parity=[pa, px], query_sha256=qa, frag_sha256=frag_hash,
                  immutable_dataset_versions_verified=True,
                  cost_side_gates_still_required=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(outcome), flush=True)


if __name__ == '__main__':
    main()
