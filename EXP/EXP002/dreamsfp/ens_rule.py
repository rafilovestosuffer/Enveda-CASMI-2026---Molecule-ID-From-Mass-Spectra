"""Apply D-2026-10-23-01 (3) to a DreamsFP-v2 seed-ensemble evaluation (dfp_train eval_ens, CPU float32).

The ensemble replaces r2b in new children iff, on identical queries, the paired mean over the four clean sets of
(A+B+ens) - (A+B+r2b, CPU s18000) has CI90 lower bound > 0 and no clean set below -0.005 (analyze_eval.rule statistic).
Also reported (not part of the rule): rule (i) ens vs A+B and (ii) ens vs A+B+D2.

usage: python ens_rule.py --dir reports/val/dfp-ev-ens-r2bc/dfp_out --name dfp_v2_ens_r2bc
                          [--r2b reports/val/dfp-ev-r2b-cpu/dfp_out/dfp_v2_r2b_cpu18000_eval_A+B+ours.parquet]
                          [--d2 reports/val/dfp-eval-d2/dfp_out/d2_eval_A+B+ours.parquet] [--out PATH]
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_eval as AE

KEY = ['q', 'qset', 'level', 'sid', 'pid']


def same_queries(a, b):
    return a[KEY].sort_values('q').reset_index(drop=True).equals(b[KEY].sort_values('q').reset_index(drop=True))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True); ap.add_argument('--name', required=True)
    ap.add_argument('--r2b', default='reports/val/dfp-ev-r2b-cpu/dfp_out/dfp_v2_r2b_cpu18000_eval_A+B+ours.parquet')
    ap.add_argument('--d2', default='reports/val/dfp-eval-d2/dfp_out/d2_eval_A+B+ours.parquet')
    ap.add_argument('--out', default=''); ap.add_argument('--n-boot', type=int, default=10000)
    a = ap.parse_args()
    ab = AE.load(os.path.join(a.dir, f'{a.name}_eval_A+B.parquet'))
    abe = AE.load(os.path.join(a.dir, f'{a.name}_eval_A+B+ours.parquet'))
    abr = AE.load(a.r2b)
    out = dict(run=a.name)
    if not same_queries(abr, abe):
        print('queries differ from the r2b CPU evaluation: no reading'); out['reading'] = 'queries differ'
    else:
        r = AE.rule(abr, abe, a.n_boot)
        r['pass'] = bool(r['ci90'][0] > 0 and r['worst_set'] >= -0.005)
        out['ens_vs_r2b'] = r
        print('ens vs r2b:', json.dumps({k: v for k, v in r.items() if k != 'per_set'}))
        print('per set:', json.dumps({k: round(v['diff'], 4) for k, v in r['per_set'].items()}))
    out['rule_i'] = AE.rule(ab, abe, a.n_boot)
    print('(i) ens vs A+B:', json.dumps({k: v for k, v in out['rule_i'].items() if k != 'per_set'}))
    if os.path.exists(a.d2):
        abd = AE.load(a.d2)
        if same_queries(abd, abe):
            out['rule_ii_vs_d2'] = AE.rule(abd, abe, a.n_boot)
            print('(ii) ens vs A+B+D2:', json.dumps({k: v for k, v in out['rule_ii_vs_d2'].items() if k != 'per_set'}))
    out['replace_r2b'] = bool(isinstance(out.get('ens_vs_r2b'), dict) and out['ens_vs_r2b']['pass'])
    print('D-2026-10-23-01 (3): ensemble replaces r2b:', out['replace_r2b'])
    if a.out:
        json.dump(out, open(a.out, 'w'), indent=1)
        print('written', a.out)


if __name__ == '__main__':
    main()
