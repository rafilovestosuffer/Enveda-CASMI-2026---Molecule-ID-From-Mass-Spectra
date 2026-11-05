"""expA188 SIM-FP reading (D-2026-11-01-05, amended -06 / -07), one shot, no retune.

R1 (predictive panel): NPX PubChem-window replay, per molecule (250), column 'A+B+ours|fp_only' of each phase's
   pcwin_per_molecule.csv (z_E = (2 z_AB + z_O) / 3, fingerprint only), SIM as z_O minus r2b as z_O, both from the one
   R1 kernel. Paired bootstrap 10,000, seed 188. PASS iff mean d > 0 and CI90 low > 0.
R2 (guard), frozen evaluator: (a) analyze_eval.rule(r2b A+B+ours, SIM A+B+ours) over the clean sets on identical
   queries: mean_clean_diff >= -0.005; (b) nplib single of the model alone (selected snapshot): SIM >= r2b - 0.005.
PASS = R1 and R2.

usage: python EXP/EXP002/simfp/rule.py --s2 reports/val/dfp-v2-simfp/dfp_out --r1 reports/val/dfp-pcwin-simfp/dfp_out
"""
import argparse, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'dreamsfp'))
import analyze_eval as AE                              # noqa: E402
from select_snapshot import scores                     # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
R2B = os.path.join(ROOT, 'reports/val/dfp-v2-r2b/dfp_out')
COL = 'A+B+ours|fp_only'
N_NPX = 250


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--s2', required=True); ap.add_argument('--r1', required=True)
    ap.add_argument('--out', default=os.path.join(ROOT, 'reports/val/simfp_rule.json'))
    a = ap.parse_args()
    out = {}
    # R1
    pr = pd.read_csv(os.path.join(a.r1, 'r2b', 'pcwin_per_molecule.csv'), index_col=0)
    ps = pd.read_csv(os.path.join(a.r1, 'simfp', 'pcwin_per_molecule.csv'), index_col=0)
    # The replay writes rows only for molecules with a PubChem window (231 of 250); the others count 0 in both arms.
    assert len(pr) == len(ps) <= N_NPX and set(pr.index) == set(ps.index), (len(pr), len(ps))
    pad = np.zeros(N_NPX - len(pr))
    x = np.concatenate([pr[COL].fillna(0.0).values, pad])
    y = np.concatenate([ps[COL].reindex(pr.index).fillna(0.0).values, pad])
    d = y - x
    rng = np.random.default_rng(188)
    bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
    lo, hi = float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))
    out['R1'] = dict(r2b=float(x.mean()), simfp=float(y.mean()), diff=float(d.mean()), ci90=[lo, hi],
                     wins=int((d > 0).sum()), losses=int((d < 0).sum()), top1_r2b=int((x == 1).sum()),
                     top1_simfp=int((y == 1).sum()), pass_=bool(d.mean() > 0 and lo > 0))
    # R2
    ab_r = AE.load(os.path.join(R2B, 'dfp_v2_r2b_ev_eval_A+B+ours.parquet'))
    ab_s = AE.load(os.path.join(a.s2, 'dfp_v2_simfp_ev_eval_A+B+ours.parquet'))
    key = ['q', 'qset', 'level', 'sid', 'pid']
    same = ab_r[key].sort_values('q').reset_index(drop=True).equals(ab_s[key].sort_values('q').reset_index(drop=True))
    assert same, 'frozen evaluator queries differ between r2b and SIM-FP'
    r2a = AE.rule(ab_r, ab_s, 10000)
    sr = scores(pd.read_parquet(os.path.join(R2B, 'dfp_v2_r2b_ev_eval.parquet')))
    ss = scores(pd.read_parquet(os.path.join(a.s2, 'dfp_v2_simfp_ev_eval.parquet')))
    out['R2'] = dict(clean=r2a, nplib_single_r2b=sr['nplib_single'], nplib_single_simfp=ss['nplib_single'],
                     snapshot_score_r2b=sr['score'], snapshot_score_simfp=ss['score'],
                     pass_a=bool(r2a['mean_clean_diff'] >= -0.005),
                     pass_b=bool(ss['nplib_single'] >= sr['nplib_single'] - 0.005))
    out['R2']['pass_'] = out['R2']['pass_a'] and out['R2']['pass_b']
    sm = os.path.join(a.s2, 'dfp_v2_simfp_ev_summary.json')
    if os.path.exists(sm):
        out['simfp_best_step'] = json.load(open(sm)).get('best_step')
    out['PASS'] = bool(out['R1']['pass_'] and out['R2']['pass_'])
    print(json.dumps({k: (v if k != 'R2' else {kk: vv for kk, vv in v.items() if kk != 'clean'}) for k, v in out.items()},
                     indent=1))
    print('R2 clean:', json.dumps({k: v for k, v in r2a.items() if k != 'per_set'}))
    json.dump(out, open(a.out, 'w'), indent=1)
    print('written', a.out, '| PASS' if out['PASS'] else '| FAIL')


if __name__ == '__main__':
    main()
