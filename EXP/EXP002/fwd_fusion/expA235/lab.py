"""expA235 (D-2026-12-01-15): E1 weight in the block fusion. Same panels, lists, base and re-rank as expA234 (lab code reused);
only the arms differ. Reference = E5 (ice / gl / e1 0.5 each, child-147). Dev 'h180' picks W* among the non-reference arms
(highest MRR, ties -> smaller E1 weight); W* advances only if dev W* - E5 > +0.002. Confirm on 'hold' (its second use; the
first was expA234's E5 confirm): PASS if W* - E5 > 0 with bootstrap CI low > 0, rank-1 wins >= 3 x losses, clean stratum > 0.
usage: python lab.py PANEL_ROOT TRAIN_PARQUET OUT_JSON
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.dataset as ds

root, train_pq, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
sys.path.insert(0, str(root))
import fwd_hold_eval as E  # noqa: E402

REF = 'E5'
ARMS = {'B': {'ice': 0.5, 'gl': 0.5},
        'E5': {'ice': 0.5, 'gl': 0.5, 'e1': 0.5},
        'W075': {'ice': 0.5, 'gl': 0.5, 'e1': 0.75},
        'W10': {'ice': 0.5, 'gl': 0.5, 'e1': 1.0},
        'W15': {'ice': 0.5, 'gl': 0.5, 'e1': 1.5},
        'W20': {'ice': 0.5, 'gl': 0.5, 'e1': 2.0},
        'W30': {'ice': 0.5, 'gl': 0.5, 'e1': 3.0},
        'Q10': {'ice': 0.25, 'gl': 0.25, 'e1': 1.0},
        'O10': {'e1': 1.0}}
CAND = [a for a in ARMS if a not in ('B', REF)]
E1W = {a: w.get('e1', 0.0) / max(sum(w.values()), 1e-9) for a, w in ARMS.items()}
B_BOOT = 10000

t = ds.dataset(train_pq).to_table(columns=['ingest_lib', 'inchikey14'], filter=ds.field('ingest_lib') == 'enveda-180').to_pandas()
E180 = set(t.inchikey14.dropna().astype(str))


def run_half(name, arms):
    d = root / name
    mols = pd.read_parquet(d / 'mols.parquet')
    C = pd.read_parquet(d / 'cands.parquet')
    mols = mols.sort_values('sel_rank').reset_index(drop=True) if 'sel_rank' in mols else mols.reset_index(drop=True)
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)} if 'adduct_counts' in mols else {}
    models = E.load_models(d, counts)
    assert {'ice', 'gl', 'e1'} <= set(models), sorted(models)
    lists = E.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    ik = {m: g for m, g in C[C.rank_prod < E.TOPK].sort_values(['mid', 'rank_prod']).groupby('mid', sort=False)}
    clean = np.zeros(len(lists), bool)
    for j, L in enumerate(lists):
        if L['n']:
            L['base'] = 1.0 / (np.arange(L['n']) + 1.0)
            g = ik[L['mid']]
            other = [k for k, tr in zip(g.ik14.astype(str), L['truth']) if not tr]
            clean[j] = not any(k in E180 for k in other)
    rr = {a: E.evaluate(lists, ARMS[a], 'within') for a in arms}
    res = dict(n=len(lists), clean_n=int(clean.sum()), arms={})
    for a in arms:
        v = rr[a]
        res['arms'][a] = dict(mrr=float(v.mean()), top1=float((v == 1).mean()),
                              r1_changed_vs_B=int(((v == 1) != (rr['B'] == 1)).sum()))
        if a != REF and a != 'B':
            dd = v - rr[REF]
            lo, hi = E.ci(dd, B_BOOT, seed=0)
            res['arms'][a].update(d_vs_E5=float(dd.mean()), ci=[lo, hi],
                                  r1_wins=int(((v == 1) & (rr[REF] != 1)).sum()), r1_losses=int(((rr[REF] == 1) & (v != 1)).sum()),
                                  d_clean=float(dd[clean].mean()) if clean.any() else None)
    return res


R = {'ref': REF}
R['h180'] = run_half('h180', list(ARMS))
dev = R['h180']['arms']
best = sorted(CAND, key=lambda a: (-round(dev[a]['mrr'], 12), E1W[a]))[0]
R['wstar'] = best
R['wstar_dev_d'] = dev[best]['d_vs_E5']
if dev[best]['d_vs_E5'] <= 0.002:
    R['verdict'] = 'FAIL (dev: no arm beats E5 by > 0.002; hold not read)'
else:
    R['hold'] = run_half('hold', ['B', REF, best])
    c = R['hold']['arms'][best]
    ok = c['d_vs_E5'] > 0 and c['ci'][0] > 0 and c['r1_wins'] >= 3 * c['r1_losses'] and (c['d_clean'] or 0) > 0
    R['verdict'] = 'PASS' if ok else 'FAIL'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(R, indent=1))
print(json.dumps({k: R[k] for k in ('wstar', 'wstar_dev_d', 'verdict')}, indent=1))
