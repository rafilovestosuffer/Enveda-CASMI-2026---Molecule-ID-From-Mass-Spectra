"""Apply the pre-registered DreamsFP-v2 adoption rule (D-2026-10-19-03) to a training kernel's evaluation parquets.

usage: python analyze_eval.py <dir with <name>_eval_*.parquet> <name> [--n-boot 10000]

Reads <name>_eval_A+B.parquet and <name>_eval_A+B+ours.parquet (written by dfp_train.run_eval with baselines A, B),
plus every other combo present, and reports per set / level the query-level MRR@25 (the v2lib quick_summary
definition) with np split into np-dev (used for snapshot selection) and np-lock (clean).
Rule: clean sets = np-lock, npo, syn, plusk; statistic = mean over the clean sets of the merged-level per-structure
RR difference (A+B+ours) - (A+B) (per set: mean over structures of the per-structure mean RR of its merged queries);
90% CI from a structure-level paired bootstrap within each set; ADOPT iff CI low > 0 and no clean set's point
estimate < -0.01.
"""
import argparse, glob, json, os, sys
import numpy as np, pandas as pd

CLEAN = ('np-lock', 'npo', 'syn', 'plusk')


def load(path):
    r = pd.read_parquet(path)
    r = r[r.level != 'molecule'].copy()
    r['set'] = r.qset
    r.loc[(r.qset == 'np') & (r.npsplit == 'dev'), 'set'] = 'np-dev'
    r.loc[(r.qset == 'np') & (r.npsplit == 'lock'), 'set'] = 'np-lock'
    return r


def table(runs):
    rows = []
    for name, r in runs.items():
        for (s, lv), g in r.groupby(['set', 'level']):
            rows.append(dict(model=name, set=s, level=lv, n=len(g), mrr=g.rr.mean(), top1=(g['rank'] <= 1).mean()))
        for lv, g in r[r.qset == 'np'].groupby('level'):
            rows.append(dict(model=name, set='np(all)', level=lv, n=len(g), mrr=g.rr.mean(), top1=(g['rank'] <= 1).mean()))
    t = pd.DataFrame(rows)
    return t.pivot_table(index=['set', 'level'], columns='model', values='mrr').round(4)


def per_structure(r, level='merged'):
    g = r[r.level == level].groupby(['set', 'sid']).rr.mean()
    return g


def rule(base, cand, n_boot=10000, seed=1):
    a = per_structure(base); b = per_structure(cand)
    out = {}
    rng = np.random.default_rng(seed)
    boots = []
    for s in CLEAN:
        if s not in a.index.get_level_values(0):
            continue
        x = a.loc[s]; y = b.loc[s].reindex(x.index)
        d = (y - x).values
        out[s] = dict(n=len(d), diff=float(d.mean()), base=float(x.mean()), cand=float(y.mean()))
        idx = rng.integers(0, len(d), (n_boot, len(d)))
        boots.append(d[idx].mean(1))
    stat = float(np.mean([v['diff'] for v in out.values()]))
    bs = np.mean(np.stack(boots), 0)
    lo, hi = float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))
    worst = min(v['diff'] for v in out.values())
    adopt = lo > 0 and worst >= -0.01
    return dict(per_set=out, mean_clean_diff=round(stat, 4), ci90=[round(lo, 4), round(hi, 4)], worst_set=round(worst, 4),
                adopt=bool(adopt))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('name'); ap.add_argument('--n-boot', type=int, default=10000)
    a = ap.parse_args()
    runs = {}
    p_ours = os.path.join(a.dir, f'{a.name}_eval.parquet')
    if os.path.exists(p_ours):
        runs['ours'] = load(p_ours)
    for p in sorted(glob.glob(os.path.join(a.dir, f'{a.name}_eval_*.parquet'))):
        runs[os.path.basename(p)[len(a.name) + 6:-8]] = load(p)
    print('runs:', list(runs))
    pd.set_option('display.width', 200)
    print(table(runs).to_string())
    res = {}
    if 'A+B' in runs and 'A+B+ours' in runs:
        res['A+B+ours_vs_A+B'] = rule(runs['A+B'], runs['A+B+ours'], a.n_boot)
        print('RULE (D-2026-10-19-03):', json.dumps(res['A+B+ours_vs_A+B'], indent=1))
    if 'A+B' in runs and 'ours' in runs:
        res['ours_vs_A+B'] = rule(runs['A+B'], runs['ours'], a.n_boot)
        print('report only, ours alone vs A+B:', json.dumps({k: v for k, v in res['ours_vs_A+B'].items() if k != 'per_set'}))
    json.dump(res, open(os.path.join(a.dir, f'{a.name}_rule.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
