"""Read expA218 (child-106 replay with per-layer snapshots) by the rules in reports/expA218_prereg_2026-11-20.md.

Written 21 Nov 2026 (~02:10 Dhaka), before the kernel runs. Nothing is tuned here.
Input: the kernel's replay_results/ (replay_ranks.csv: rows = molecule_id, columns = answer files, value = rank 1-25 of
the true metric identity, 0 = absent; plus the layer audits). Optional second argument: expA215's replay_ranks.csv
for rule 4 (child-106 final vs child-100 final on the same molecules).
Adds a loss breakdown (reported only, not a rule): where the truth sits in each snapshot and what each layer did to
correct heads (lost) and wrong heads (rescued).
usage: python EXP/EXP002/harness/read_expA218.py [reports/val/expA218/replay_results] [<expA215 replay_ranks.csv>]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

N_BOOT, SEED = 10_000, 0
SNAP = ['s0_prenet', 's1_net', 's2_overlay', 's3_fr', 's4_p5']
ABL = 's2b_nonet_overlay'
AUDITS = ['n035net_audit.json', 'fr3to25_audit.json', 'p5tail_audit.json']


def rr(col):
    r = col.astype(int).to_numpy()
    return np.where(r > 0, 1.0 / np.maximum(r, 1), 0.0)


def paired(a, b):
    d = b - a
    rng = np.random.default_rng(SEED)
    bs = d[rng.integers(0, len(d), size=(N_BOOT, len(d)))].mean(axis=1)
    lo, hi = float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))
    return dict(delta=round(float(d.mean()), 4), ci95=[round(lo, 4), round(hi, 4)], up=int((d > 0).sum()),
                down=int((d < 0).sum()), n=int(len(d)), sign='above 0' if lo > 0 else ('below 0' if hi < 0 else 'crosses 0'))


def col(R, name):
    hits = [c for c in R.columns if Path(c).name == f'submission_{name}.csv']
    return hits[0] if len(hits) == 1 else None


def buckets(r):
    r = r.astype(int)
    return dict(rank1=int((r == 1).sum()), rank2_5=int(((r >= 2) & (r <= 5)).sum()),
                rank6_25=int((r >= 6).sum()), absent=int((r == 0).sum()))


def read(d, ref215=None):
    d = Path(d)
    R = pd.read_csv(d / 'replay_ranks.csv', index_col='molecule_id')
    out = dict(source=str(d), n_molecules=len(R), files=list(R.columns))
    cols = {s: col(R, s) for s in SNAP + [ABL]}
    final = 'submission.csv' if 'submission.csv' in R.columns else None
    miss = [s for s in SNAP if cols[s] is None] + ([] if final else ['submission.csv'])
    if miss:
        out['verdict'] = f'NO READING: missing {miss}'
        return out
    # Rule 1: harness check
    same = int((R[cols['s4_p5']].astype(int) == R[final].astype(int)).sum())
    lists_equal = None
    a, b = d / Path(cols['s4_p5']).name, d / 'submission.csv'
    if a.exists() and b.exists():
        A = pd.read_csv(a, dtype=str, keep_default_na=False).set_index('molecule_id').smiles
        B = pd.read_csv(b, dtype=str, keep_default_na=False).set_index('molecule_id').smiles
        lists_equal = bool(A.reindex(B.index).equals(B))
    aud = {}
    for n in AUDITS:
        p = d / n
        aud[n] = (json.loads(p.read_text(encoding='utf-8')).get('status') if p.exists() else 'missing')
    out['rule1'] = dict(final_ranks_equal=f'{same}/{len(R)}', final_lists_equal=lists_equal, audits=aud)
    out['rule1_pass'] = same == len(R) and lists_equal is not False
    not_read = {n for n, s in aud.items() if s == 'missing' or ('error' in str(s).lower()) or ('kept' in str(s).lower())}
    out['layers_not_read'] = sorted(not_read)
    # Rule 2: layer table
    v = {s: rr(R[cols[s]]) for s in SNAP}
    table = {'network (s1-s0)': paired(v['s0_prenet'], v['s1_net']),
             'overlay (s2-s1)': paired(v['s1_net'], v['s2_overlay']),
             'FR 3-25 (s3-s2)': paired(v['s2_overlay'], v['s3_fr']),
             'P5 tail (s4-s3)': paired(v['s3_fr'], v['s4_p5']),
             'all child-106 layers (s4-s0)': paired(v['s0_prenet'], v['s4_p5'])}
    if cols[ABL]:
        table['network given overlay (s2-s2b)'] = paired(rr(R[cols[ABL]]), v['s2_overlay'])
    out['rule2_layers'] = table
    # Rule 3 (statement only; child-106 public 0.495 > child-100 0.492, so a negative layer is not a reason against Pick A)
    out['rule3'] = {k: ('reason against Pick A only if child-106 public <= child-100 public (0.495 > 0.492: not triggered)'
                        if t['sign'] == 'below 0' else 'no action') for k, t in table.items()}
    # Rule 4: cross-replay with expA215
    if ref215 and Path(ref215).exists():
        R2 = pd.read_csv(ref215, index_col='molecule_id')
        c100 = 'submission_final_c100.csv' if 'submission_final_c100.csv' in R2.columns else None
        common = R.index.intersection(R2.index)
        if c100 and len(common):
            out['rule4_c106_minus_c100'] = paired(rr(R2.loc[common, c100]), rr(R.loc[common, final]))
    # Loss breakdown (reported only)
    out['where_truth_sits'] = {s: buckets(R[cols[s]]) for s in SNAP}
    moves = {}
    for x, y in zip(SNAP[:-1], SNAP[1:]):
        a, b = R[cols[x]].astype(int), R[cols[y]].astype(int)
        moves[f'{x}->{y}'] = dict(heads_gained=int(((b == 1) & (a != 1)).sum()), heads_lost=int(((a == 1) & (b != 1)).sum()),
                                  entered_top25=int(((a == 0) & (b > 0)).sum()), left_top25=int(((a > 0) & (b == 0)).sum()))
    out['head_moves'] = moves
    out['scores'] = {s: dict(mrr=round(float(v[s].mean()), 4), top1=round(float((R[cols[s]] == 1).mean()), 4),
                             top25=round(float((R[cols[s]] > 0).mean()), 4)) for s in SNAP}
    out['verdict'] = ('HARNESS FAIL: layer table not usable (rule 1)' if not out['rule1_pass']
                      else 'read: see rule2_layers / where_truth_sits')
    return out


if __name__ == '__main__':
    d = Path(sys.argv[1] if len(sys.argv) > 1 else 'reports/val/expA218/replay_results')
    ref = sys.argv[2] if len(sys.argv) > 2 else None
    if not (d / 'replay_ranks.csv').exists():
        print(json.dumps(dict(verdict=f'no replay_ranks.csv under {d} yet')))
        sys.exit(0)
    res = read(d, ref)
    print(json.dumps(res, indent=1))
    (d / 'expA218_reading.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
