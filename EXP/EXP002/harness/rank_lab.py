"""expA174 / D-2026-10-24-26 reading: rankers for engine 1's generated class-3 candidates, fitted on the NP-library queries of
lab v12 and tested ONCE on its NP-example queries.

Input: reports/val/ranklab-s*/dfp_out/ranklab_cands_*.parquet and ranklab_queries_*.parquet (genlab_rank.py).
Rankers (fixed before any lab v12 number):
  R0  D2 f.z (the lab baseline);
  R1  z(D2 f.z within the query) + w1 * log1p(n_par)                       (multi-parent support);
  R2  R1 + w2 * fr_int                                                    (+ fragment explanation);
  R3  LightGBM lambdarank (100 trees, 15 leaves, lr 0.05, seed 0) on z(D2), n_par, n_par_spec, n_par_ms2, src_der, src_sw,
      best_spec_sim, best_ms2, best_par_tan, fr_int, fr_int_mean, fr_cnt, fr_top10, fr_strict;
  w1 in {0, 0.25, 0.5, 1, 2}, w2 in {0, 0.5, 1, 2, 4}: grid on the NP-library queries (rank-1 count, ties -> MRR).
Selection: among R1 / R2 / R3, the best by NP-library rank-1 (ties -> MRR). Test (NP examples, all queries, truths not
generated count 0): rank-1 and MRR vs R0, paired bootstrap (2,000 resamples of queries, seed 0) of the MRR difference.
RULE: the selected ranker is adopted for generated class-3 candidates iff on NP: rank-1 >= R0 + 5 AND the MRR difference's
90 % bootstrap interval is above 0. Output: reports/val/ranklab.json.
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
C = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(ROOT / 'reports/val/ranklab-s*/dfp_out/ranklab_cands_*.parquet')))], ignore_index=True)
Q = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(ROOT / 'reports/val/ranklab-s*/dfp_out/ranklab_queries_*.parquet')))], ignore_index=True)
C['zfz'] = C.groupby('qsid').fz_d2.transform(lambda x: (x - x.mean()) / (x.std() + 1e-9) if len(x) > 1 else x * 0.0)
FEAT = ['zfz', 'n_par', 'n_par_spec', 'n_par_ms2', 'src_der', 'src_sw', 'best_spec_sim', 'best_ms2', 'best_par_tan',
        'fr_int', 'fr_int_mean', 'fr_cnt', 'fr_top10', 'fr_strict']


def truth_ranks(df, score):
    """rank of the truth per query (1-based; 0 = not generated) under `score` (higher first; ties -> worse)."""
    out = {}
    for q, g in df.assign(_s=score).groupby('qsid', sort=False):
        t = g[g.is_truth == 1]
        if len(t):
            out[q] = int((g._s.values > t._s.values[0]).sum() + (g._s.values == t._s.values[0]).sum())
    return out


def summary(ranks, queries):
    r = np.array([ranks.get(q, 0) for q in queries])
    return dict(rank1=int((r == 1).sum()), top3=int(((r >= 1) & (r <= 3)).sum()),
                mrr=float(np.where(r >= 1, 1.0 / np.maximum(r, 1), 0.0).mean())), r


def main():
    qn = Q[Q.fold == 'nplib'].qsid.tolist(); qp = Q[Q.fold == 'np'].qsid.tolist()
    Cn, Cp = C[C.fold == 'nplib'], C[C.fold == 'np']
    res = dict(queries=dict(nplib=len(qn), np=len(qp)), truth_generated=dict(nplib=int(Q[Q.fold == 'nplib'].truth_gen.sum()),
                                                                           np=int(Q[Q.fold == 'np'].truth_gen.sum())),
               cands_per_query=round(float(Q.n_cand.mean()), 1))
    base_n, _ = summary(truth_ranks(Cn, Cn.fz_d2.values), qn)
    grid = []
    for w1 in (0, 0.25, 0.5, 1, 2):
        for w2 in (0, 0.5, 1, 2, 4):
            s = Cn.zfz.values + w1 * np.log1p(Cn.n_par.values) + w2 * Cn.fr_int.values
            sm, _ = summary(truth_ranks(Cn, s), qn)
            grid.append((sm['rank1'], sm['mrr'], w1, w2))
    grid.sort(key=lambda x: (-x[0], -x[1]))
    r1 = max([g for g in grid if g[3] == 0], key=lambda x: (x[0], x[1]))
    r2 = grid[0]
    import lightgbm as lgb
    tr = Cn.sort_values('qsid', kind='stable')
    grp = tr.groupby('qsid', sort=False).size().values
    m = lgb.LGBMRanker(n_estimators=100, num_leaves=15, learning_rate=0.05, random_state=0, verbose=-1)
    m.fit(tr[FEAT].values, tr.is_truth.values, group=grp)
    # in-sample nplib fit of R3 is optimistic for selection; use 5-fold out-of-fold scores on nplib for the selection step
    oof = np.zeros(len(tr)); qs = tr.qsid.unique(); rng = np.random.default_rng(0); fold_of = dict(zip(qs, rng.integers(0, 5, len(qs))))
    fo = tr.qsid.map(fold_of).values
    for k in range(5):
        a, b = tr[fo != k], tr[fo == k]
        if b.empty:
            continue
        mk = lgb.LGBMRanker(n_estimators=100, num_leaves=15, learning_rate=0.05, random_state=0, verbose=-1)
        mk.fit(a[FEAT].values, a.is_truth.values, group=a.groupby('qsid', sort=False).size().values)
        oof[fo == k] = mk.predict(b[FEAT].values)
    r3n, _ = summary(truth_ranks(tr, oof), qn)
    sel = [('R1', r1[0], r1[1]), ('R2', r2[0], r2[1]), ('R3', r3n['rank1'], r3n['mrr'])]
    best = max(sel, key=lambda x: (x[1], x[2]))
    res['nplib'] = dict(R0=base_n, R1=dict(rank1=r1[0], mrr=round(r1[1], 4), w1=r1[2]), R2=dict(rank1=r2[0], mrr=round(r2[1], 4), w1=r2[2], w2=r2[3]),
                        R3_oof=r3n, selected=best[0])
    # ---- the one test on NP examples
    s0 = Cp.fz_d2.values
    if best[0] == 'R1':
        s1 = Cp.zfz.values + r1[2] * np.log1p(Cp.n_par.values)
    elif best[0] == 'R2':
        s1 = Cp.zfz.values + r2[2] * np.log1p(Cp.n_par.values) + r2[3] * Cp.fr_int.values
    else:
        s1 = m.predict(Cp[FEAT].values)
    b0, rr0 = summary(truth_ranks(Cp, s0), qp)
    b1, rr1 = summary(truth_ranks(Cp, s1), qp)
    d = np.where(rr1 >= 1, 1.0 / np.maximum(rr1, 1), 0.0) - np.where(rr0 >= 1, 1.0 / np.maximum(rr0, 1), 0.0)
    bs = np.random.default_rng(0)
    boots = np.array([d[bs.integers(0, len(d), len(d))].mean() for _ in range(2000)])
    lo, hi = np.percentile(boots, [5, 95])
    res['np_test'] = dict(R0=b0, selected=best[0], sel=b1, mrr_diff=round(float(d.mean()), 4), ci90=[round(float(lo), 4), round(float(hi), 4)],
                          adopted=bool(b1['rank1'] >= b0['rank1'] + 5 and lo > 0))
    out = ROOT / 'reports/val/ranklab.json'
    json.dump(res, open(out, 'w'), indent=1, default=float)
    print(json.dumps(res, default=float))


if __name__ == '__main__':
    main()
