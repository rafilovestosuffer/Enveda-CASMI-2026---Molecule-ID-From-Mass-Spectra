"""expA236 (D-2026-12-01-18): which E1 checkpoint (or ensemble) in the W30 fusion? Same panels, lists, base and re-rank as
expA234 / expA235; the E1 score dict is swapped. Variants (scores of the October e1big eval kernel, same candidates):
  E1   = the deployed E1 (reference; identical to the panel's gl_e1.json)
  BIG  = E1-big (E1 continued on ~3.9x more enveda-180 spectra, expA74)
  ENS2 = mean raw score of E1 and E1-big;  ENS4 = mean of E1, E1-big, E1-v2 seed 0, E1-v2 seed 1 (members that scored it)
Arms: W30 (ice / gl / e1 0.5 / 0.5 / 3.0) with each variant; E5 with each variant reported too (descriptive).
Dev 'h180' picks V* among BIG / ENS2 / ENS4 under W30 (highest MRR, ties -> fewer runs); V* advances only if dev V* - E1
> +0.002. Confirm 'hold' (third use): PASS if V* - E1 > 0 with CI low > 0, rank-1 wins >= 2 x losses, clean > 0.
usage: python lab.py PANEL_ROOT E1BIG_EVAL_DIR TRAIN_PARQUET OUT_JSON
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

root, evd, train_pq, out = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
sys.path.insert(0, str(root))
import fwd_hold_eval as E  # noqa: E402

W30 = {'ice': 0.5, 'gl': 0.5, 'e1': 3.0}
E5 = {'ice': 0.5, 'gl': 0.5, 'e1': 0.5}
RUNS = {'E1': 1, 'BIG': 1, 'ENS2': 2, 'ENS4': 4}
B_BOOT = 10000

t = ds.dataset(train_pq).to_table(columns=['ingest_lib', 'inchikey14'], filter=ds.field('ingest_lib') == 'enveda-180').to_pandas()
E180 = set(t.inchikey14.dropna().astype(str))


def mean_dicts(ds_):
    out = {}
    for mid in set().union(*[d.keys() for d in ds_]):
        acc = {}
        for d in ds_:
            for s, v in (d.get(mid) or {}).items():
                if v is not None and np.isfinite(float(v)):
                    acc.setdefault(s, []).append(float(v))
        out[mid] = {s: float(np.mean(v)) for s, v in acc.items()}
    return out


def run_half(name, variants):
    d = root / name
    mols = pd.read_parquet(d / 'mols.parquet')
    C = pd.read_parquet(d / 'cands.parquet')
    mols = mols.sort_values('sel_rank').reset_index(drop=True) if 'sel_rank' in mols else mols.reset_index(drop=True)
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)} if 'adduct_counts' in mols else {}
    models = E.load_models(d, counts)
    raw = {k: json.loads((evd / f'{name}_{k}' / 'gl_e1.json').read_text()) for k in ('e1', 'e1big', 'e1v2s0', 'e1v2s1')}
    assert raw['e1'] == models['e1'], 'panel E1 differs from the eval kernel E1'
    V = {'E1': raw['e1'], 'BIG': raw['e1big'], 'ENS2': mean_dicts([raw['e1'], raw['e1big']]),
         'ENS4': mean_dicts([raw['e1'], raw['e1big'], raw['e1v2s0'], raw['e1v2s1']])}
    lists = E.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    ik = {m: g for m, g in C[C.rank_prod < E.TOPK].sort_values(['mid', 'rank_prod']).groupby('mid', sort=False)}
    clean = np.zeros(len(lists), bool)
    for j, L in enumerate(lists):
        if L['n']:
            L['base'] = 1.0 / (np.arange(L['n']) + 1.0)
            g = ik[L['mid']]
            other = [k for k, tr in zip(g.ik14.astype(str), L['truth']) if not tr]
            clean[j] = not any(k in E180 for k in other)
    res = dict(n=len(lists), arms={})
    rr = {}
    for v in variants:
        L2 = E.build_lists(C, mols, dict(models, e1=V[v]), 'prod', 'is_truth_taut')
        for L in L2:
            if L['n']:
                L['base'] = 1.0 / (np.arange(L['n']) + 1.0)
        for arm, w in (('W30', W30), ('E5', E5)):
            rr[(arm, v)] = E.evaluate(L2, w, 'within')
    for (arm, v), x in rr.items():
        r = dict(mrr=float(x.mean()), top1=float((x == 1).mean()))
        if v != 'E1':
            dd = x - rr[(arm, 'E1')]
            lo, hi = E.ci(dd, B_BOOT, seed=0)
            r.update(d_vs_E1=float(dd.mean()), ci=[lo, hi], r1_wins=int(((x == 1) & (rr[(arm, 'E1')] != 1)).sum()),
                     r1_losses=int(((rr[(arm, 'E1')] == 1) & (x != 1)).sum()), d_clean=float(dd[clean].mean()))
        res['arms'][f'{arm}|{v}'] = r
    return res


R = {}
R['h180'] = run_half('h180', ['E1', 'BIG', 'ENS2', 'ENS4'])
dev = R['h180']['arms']
best = sorted(['BIG', 'ENS2', 'ENS4'], key=lambda v: (-round(dev[f'W30|{v}']['mrr'], 12), RUNS[v]))[0]
R['vstar'] = best
R['vstar_dev_d'] = dev[f'W30|{best}']['d_vs_E1']
if R['vstar_dev_d'] <= 0.002:
    R['verdict'] = 'FAIL (dev: no variant beats E1 by > 0.002 under W30; hold not read)'
else:
    R['hold'] = run_half('hold', ['E1', best])
    c = R['hold']['arms'][f'W30|{best}']
    ok = c['d_vs_E1'] > 0 and c['ci'][0] > 0 and c['r1_wins'] >= 2 * c['r1_losses'] and c['d_clean'] > 0
    R['verdict'] = 'PASS' if ok else 'FAIL'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ('vstar', 'vstar_dev_d', 'verdict')}, indent=1))
