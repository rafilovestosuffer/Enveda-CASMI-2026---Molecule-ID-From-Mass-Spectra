"""expA234 (D-2026-12-01-12): E1 (timsTOF GLACIER fine-tune) as a third re-scorer in the 0.514 block's same-formula fusion.

Panels: HOLD-180 fwd_hold halves (HF rafi-gpu-data/enveda-holdpanel; local copy tmp/holdpanel_hf/{h180,hold}).
Per molecule: top 25 by rank_prod, base score 1/(i+1) (the block's base), within-formula re-rank = fwd_hold_eval.order_within
(= gl_fuse.rerank_multi, min_covered 2, tie grid 1e-9). Arms: B = ice 0.5 + gl 0.5 (the block); E3 = ice/gl/e1 1/3 each;
E5 = ice/gl/e1 0.5 each. Dev 'h180' picks E*; confirm 'hold' read once. Loaders and re-rank code reused unchanged.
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

ARMS = {'B': {'ice': 0.5, 'gl': 0.5}, 'E3': {'ice': 1 / 3, 'gl': 1 / 3, 'e1': 1 / 3}, 'E5': {'ice': 0.5, 'gl': 0.5, 'e1': 0.5}}
B_BOOT = 10000

t = ds.dataset(train_pq).to_table(columns=['ingest_lib', 'inchikey14'], filter=ds.field('ingest_lib') == 'enveda-180').to_pandas()
E180 = set(t.inchikey14.dropna().astype(str))


def run_half(name):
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
    rr = {a: E.evaluate(lists, w, 'within') for a, w in ARMS.items()}
    r0 = E.evaluate(lists, {}, 'within')
    res = dict(n=len(lists), clean_n=int(clean.sum()), base_mrr=float(r0.mean()),
               arms={a: dict(mrr=float(v.mean()), top1=float((v == 1).mean())) for a, v in rr.items()})
    for a in ('E3', 'E5'):
        dd = rr[a] - rr['B']
        lo, hi = E.ci(dd, B_BOOT, seed=0)
        res['arms'][a].update(d_vs_B=float(dd.mean()), ci=[lo, hi], r1_wins=int(((rr[a] == 1) & (rr['B'] != 1)).sum()),
                              r1_losses=int(((rr['B'] == 1) & (rr[a] != 1)).sum()), d_clean=float(dd[clean].mean()) if clean.any() else None,
                              d_dirty=float(dd[~clean].mean()) if (~clean).any() else None)
    dB = rr['B'] - r0
    res['arms']['B'].update(d_vs_base=float(dB.mean()), ci_vs_base=list(E.ci(dB, B_BOOT, seed=0)))
    return res


R = {}
R['h180'] = run_half('h180')
dev = R['h180']['arms']
estar = 'E3' if dev['E3']['d_vs_B'] >= dev['E5']['d_vs_B'] else 'E5'
R['estar'] = estar
R['hold'] = run_half('hold')
c = R['hold']['arms'][estar]
ok = c['d_vs_B'] > 0 and c['ci'][0] > 0 and c['r1_wins'] >= c['r1_losses'] and (c['d_clean'] or 0) > 0
R['verdict'] = 'PASS' if ok else 'FAIL'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
