"""Read expA215 (child-100 replay + N-1c LAM ladder) by the rules in reports/expA215_prereg_2026-11-16.md.

Written 17 Nov 2026, before the kernel runs (it starts after the 21 Nov quota reset). Nothing is tuned here.
Input: the kernel's replay_results/replay_ranks.csv (rows = molecule_id, columns = answer files, value = rank 1-25
of the true InChIKey-14, 0 = absent).
usage: python EXP/EXP002/harness/read_expA215.py [reports/val/expA215/replay_results/replay_ranks.csv]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

N_BOOT, SEED = 10_000, 0
FINAL, L = 'submission_final_c100.csv', lambda x: f'submission_lam{x:03d}.csv'


def rr(col):
    r = col.astype(int).to_numpy()
    return np.where(r > 0, 1.0 / np.maximum(r, 1), 0.0)


def paired(a, b):
    """mean(b - a) and a 95% percentile CI from a paired bootstrap over molecules (fixed seed)."""
    d = b - a
    rng = np.random.default_rng(SEED)
    idx = rng.integers(0, len(d), size=(N_BOOT, len(d)))
    bs = d[idx].mean(axis=1)
    return dict(delta=float(d.mean()), ci_lo=float(np.quantile(bs, 0.025)), ci_hi=float(np.quantile(bs, 0.975)),
                up=int((d > 0).sum()), down=int((d < 0).sum()), n=int(len(d)))


def read(path):
    R = pd.read_csv(path, index_col='molecule_id')
    out = dict(source=str(path), n_molecules=len(R), files=list(R.columns))
    need = [FINAL] + [L(x) for x in (0, 35, 40)]
    miss = [c for c in need if c not in R.columns]
    if miss:
        out['verdict'] = f'NO READING: missing {miss}'
        return out
    # Rule 1: harness check (ranks are what the scorer stores; equal ranks on every list is the reading we can make)
    same = int((R[L(35)].astype(int) == R[FINAL].astype(int)).sum())
    out['rule1_lam035_equals_final'] = f'{same}/{len(R)}'
    out['rule1_pass'] = same >= 224 if len(R) == 226 else same >= len(R) - 2
    # Rule 2: network lever sign check
    out['rule2_lam035_minus_lam000'] = paired(rr(R[L(0)]), rr(R[L(35)]))
    # Rule 3: child-102 (LAM 0.40) vs child-100 (LAM 0.35) for the final portfolio
    r3 = paired(rr(R[L(35)]), rr(R[L(40)]))
    out['rule3_lam040_minus_lam035'] = r3
    if not out['rule1_pass']:
        out['verdict'] = 'HARNESS FAIL: no LAM conclusion (rule 1)'
    else:
        out['verdict'] = ('child-102 replaces child-100 in the final picks' if r3['ci_lo'] > 0
                          else 'child-100 stays in the final picks')
    # Rule 4: layer table, reported only
    out['rule4_layers'] = {c: dict(mrr=round(float(rr(R[c]).mean()), 4), top1=round(float((R[c] == 1).mean()), 4),
                                   top25=round(float((R[c] > 0).mean()), 4)) for c in R.columns}
    return out


if __name__ == '__main__':
    p = Path(sys.argv[1] if len(sys.argv) > 1 else 'reports/val/expA215/replay_results/replay_ranks.csv')
    res = read(p)
    print(json.dumps(res, indent=1))
    if p.exists():
        (p.parent / 'expA215_reading.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
