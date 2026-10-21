"""Apply D-2026-10-20-16 to a DreamsFP-v2 run evaluated snapshot by snapshot on CPU (eval_ckpt phases named
<prefix><step>): (1) snapshot = argmax of 0.5 np-dev single + 0.5 nplib single MRR of the model alone (ties -> later
step; the np(all) score of the old trainer code is reported, not used); (2) rule (i) = D-2026-10-19-03 on that snapshot
(analyze_eval.rule on <prefix><step>_eval_A+B / _eval_A+B+ours); (3) (ii) the paired mean over the clean sets of
(A+B+ours) - (A+B+D2) on identical queries (D2 = reports/val/dfp-eval-d2/dfp_out/d2_eval_A+B+ours.parquet) must be > 0.

usage: python select_snapshot.py --dirs DIR[,DIR...] --prefix dfp_v2_r1i_ev --steps 2000,4000,6000,8000,10000,12000
                                 [--d2 reports/val/dfp-eval-d2/dfp_out] [--out reports/val/dfp_v2_r1i_rule.json]
"""
import argparse, json, os, sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_eval as AE


def scores(r):
    s = r[r.level == 'single']
    npd = float(s[(s.qset == 'np') & (s.npsplit == 'dev')].rr.mean())
    npa = float(s[s.qset == 'np'].rr.mean())
    nl = float(s[s.qset == 'nplib'].rr.mean())
    return dict(score=round(0.5 * npd + 0.5 * nl, 4), score_np_all=round(0.5 * npa + 0.5 * nl, 4),
                np_dev_single=round(npd, 4), np_all_single=round(npa, 4), nplib_single=round(nl, 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dirs', required=True); ap.add_argument('--prefix', required=True)
    ap.add_argument('--steps', default='2000,4000,6000,8000,10000,12000')
    ap.add_argument('--d2', default='reports/val/dfp-eval-d2/dfp_out'); ap.add_argument('--out', default='')
    ap.add_argument('--n-boot', type=int, default=10000)
    ap.add_argument('--single', default='', help='a run that selected its snapshot in-kernel: read <dir>/<single>_eval_A+B(+ours)')
    a = ap.parse_args()
    if a.single:
        return single(a)
    steps = [int(x) for x in a.steps.split(',')]
    where = {}
    for d in a.dirs.split(','):
        for st in steps:
            if os.path.exists(os.path.join(d, f'{a.prefix}{st}_eval.parquet')):
                where[st] = d
    missing = [st for st in steps if st not in where]
    if missing:
        print('missing snapshot evaluations:', missing); sys.exit(2)
    tab = {}
    for st in steps:
        r = pd.read_parquet(os.path.join(where[st], f'{a.prefix}{st}_eval.parquet'))
        tab[st] = scores(r)
        print(st, json.dumps(tab[st]))
    best = max(steps, key=lambda st: (tab[st]['score'], st))
    best_old = max(steps, key=lambda st: (tab[st]['score_np_all'], st))
    d, nm = where[best], f'{a.prefix}{best}'
    print(f'selected step {best} (np(all) score would pick {best_old})')
    ab = AE.load(os.path.join(d, f'{nm}_eval_A+B.parquet'))
    abo = AE.load(os.path.join(d, f'{nm}_eval_A+B+ours.parquet'))
    rule_i = AE.rule(ab, abo, a.n_boot)
    print('rule (i) A+B+ours vs A+B:', json.dumps({k: v for k, v in rule_i.items() if k != 'per_set'}))
    out = dict(snapshots=tab, selected_step=best, np_all_would_select=best_old, rule_i=rule_i)
    p2 = os.path.join(a.d2, 'd2_eval_A+B+ours.parquet')
    if os.path.exists(p2):
        abd = AE.load(p2)
        key = ['q', 'qset', 'level', 'sid', 'pid']
        same = abd[key].sort_values('q').reset_index(drop=True).equals(abo[key].sort_values('q').reset_index(drop=True))
        if same:
            rule_ii = AE.rule(abd, abo, a.n_boot)
            rule_ii['pass'] = bool(rule_ii['mean_clean_diff'] > 0)
            print('(ii) A+B+ours vs A+B+D2:', json.dumps({k: v for k, v in rule_ii.items() if k != 'per_set'}))
            out['rule_ii_vs_d2'] = rule_ii
        else:
            print('(ii) not computed: D2 and this run were not evaluated on identical queries')
            out['rule_ii_vs_d2'] = 'queries differ'
    out['pass_i'] = bool(rule_i['adopt'])
    out['pass_ii'] = bool(isinstance(out.get('rule_ii_vs_d2'), dict) and out['rule_ii_vs_d2']['pass'])
    print('PASS (i)', out['pass_i'], '| PASS (ii)', out['pass_ii'])
    if a.out:
        json.dump(out, open(a.out, 'w'), indent=1)
        print('written', a.out)


def single(a):
    d, nm = a.dirs.split(',')[0], a.single
    ab = AE.load(os.path.join(d, f'{nm}_eval_A+B.parquet'))
    abo = AE.load(os.path.join(d, f'{nm}_eval_A+B+ours.parquet'))
    out = dict(run=nm, ours=scores(pd.read_parquet(os.path.join(d, f'{nm}_eval.parquet'))))
    sp = os.path.join(d, f'{nm}_summary.json')
    if os.path.exists(sp):
        sm = json.load(open(sp))
        out['in_kernel_best_step'] = sm.get('best_step')
        out['in_kernel_scores'] = {k: v.get('score') for k, v in (sm.get('evals') or {}).items() if isinstance(v, dict) and 'score' in v}
    print(json.dumps(out))
    out['rule_i'] = AE.rule(ab, abo, a.n_boot)
    print('rule (i) A+B+ours vs A+B:', json.dumps({k: v for k, v in out['rule_i'].items() if k != 'per_set'}))
    p2 = os.path.join(a.d2, 'd2_eval_A+B+ours.parquet')
    abd = AE.load(p2)
    key = ['q', 'qset', 'level', 'sid', 'pid']
    if abd[key].sort_values('q').reset_index(drop=True).equals(abo[key].sort_values('q').reset_index(drop=True)):
        r2 = AE.rule(abd, abo, a.n_boot); r2['pass'] = bool(r2['mean_clean_diff'] > 0)
        print('(ii) A+B+ours vs A+B+D2:', json.dumps({k: v for k, v in r2.items() if k != 'per_set'}))
        out['rule_ii_vs_d2'] = r2
    else:
        print('(ii) not computed: queries differ from D2\'s'); out['rule_ii_vs_d2'] = 'queries differ'
    out['pass_i'] = bool(out['rule_i']['adopt'])
    out['pass_ii'] = bool(isinstance(out['rule_ii_vs_d2'], dict) and out['rule_ii_vs_d2']['pass'])
    print('PASS (i)', out['pass_i'], '| PASS (ii)', out['pass_ii'])
    if a.out:
        json.dump(out, open(a.out, 'w'), indent=1)
        print('written', a.out)


if __name__ == '__main__':
    main()
