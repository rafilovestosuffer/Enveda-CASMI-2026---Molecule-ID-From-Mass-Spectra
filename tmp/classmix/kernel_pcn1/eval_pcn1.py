"""expA182 (proposed) reading for the PC_N1 kernels. Run on the laptop after downloading the 4 kernel outputs:
    python tmp/classmix/kernel_pcn1/eval_pcn1.py <dir_H0> <dir_H1> <dir_N0> <dir_N1>
Implements the rule in tmp/classmix/kernel_pcn1/RULE_expA182.txt exactly (no other arms, no other thresholds)."""
import glob, sys, numpy as np, pandas as pd

ARMS = ['A1c', 'A2c', 'A1', 'A2']                       # preference order (cheapest calibrated first)
S_TAU, POP_TAU, REL_TH, REL_PROMO = 6.0, 5.0, 600.0, 150.0
SLOTS_AGG, SLOTS_GEN = [2, 4, 6, 8, 10], [4, 8, 12, 16, 20]
N_TOTAL = {'H': 1200, 'N': 2818}                       # N: molecules with n_window <= 5,000 cannot change (delta 0)
REF = {'H': 'reports/val/enveda-exp002-fwd-hold-h180/mols.parquet', 'N': 'reports/val/pc_dump_all/*_meta.parquet'}


def final_rr(M, a):
    """Slot proxy of the c078b-a merge under dbdrop (truth absent from the base list): PubChem rank r <= 5 goes to
    slot r of the aggressive / gentle slot set; promote moves PubChem rank 1 to position 1. lib_max < 0.9 assumed."""
    rel = (M[f'{a}_fz_top'] - M['best_pool_fz']).where(np.isfinite(M['best_pool_fz']), 1e9).fillna(-1e9)
    promo = ((M[f'{a}_S'] > S_TAU) & (M[f'{a}_top_pop'] >= POP_TAU)) | (rel > REL_PROMO)
    r = M[f'{a}_rank'].fillna(0).astype(int).values
    rc = np.where((r >= 1) & (r <= 5), r, 0)
    pos = np.where(rc > 0, np.where(rel.values > REL_TH, np.take([0] + SLOTS_AGG, rc), np.take([0] + SLOTS_GEN, rc)), 0)
    pos = np.where(promo.values & (r == 1), 1, pos)
    return np.where(pos > 0, 1.0 / np.maximum(pos, 1), 0.0), promo.values


def boot(d, n_total, B=10000, seed=0):
    d = np.concatenate([d, np.zeros(n_total - len(d))])
    rng = np.random.default_rng(seed); idx = rng.integers(0, len(d), (B, len(d)))
    m = d[idx].mean(1)
    return d.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5)


def main(dirs):
    M = pd.concat([pd.read_parquet(f) for d in dirs for f in glob.glob(f'{d}/*_meta.parquet')]).drop_duplicates('mid')
    M['panel'] = np.where(M.mid.isin(pd.read_parquet(REF['H'], columns=['mid']).mid), 'H', 'N')
    verdict = {}
    for p in ('H', 'N'):
        X = M[M.panel == p].copy()
        ref = pd.concat([pd.read_parquet(f, columns=['mid', 'truth_in_short', 'truth_in_window']) for f in glob.glob(REF[p])]).drop_duplicates('mid')
        J = X.merge(ref, on='mid', suffixes=('', '_ref'))
        par = (J.par_in_short == J.truth_in_short).mean(); parw = (J.truth_in_window == J.truth_in_window_ref).mean()
        print(f'[{p}] molecules {len(X)} | parity in_short {par:.4f} | parity in_window {parw:.4f} | pop parts {X.pop_parts.iloc[0] if len(X) else ""}')
        g0 = par >= 0.99 and parw >= 0.99 and len(X) >= 0.98 * (N_TOTAL['H'] if p == 'H' else 1383)
        rr0, pr0 = final_rr(X, 'A0')
        verdict[p] = dict(gate0=g0)
        for a in ARMS:
            rr, pr = final_rr(X, a)
            mean, lo, hi = boot(rr - rr0, N_TOTAL[p])
            ch, chlo, chhi = boot((1 / X[f'{a}_rank'].replace(0, np.inf)).values - (1 / X['A0_rank'].replace(0, np.inf)).values, N_TOTAL[p])
            g1 = int(((rr == 1) & (rr0 < 1)).sum()); l1 = int(((rr0 == 1) & (rr < 1)).sum())
            newwrong = int((pr & ~pr0 & (X[f'{a}_rank'] != 1).values).sum())
            top5_new = int((X[f'{a}_rank'].between(1, 5) & ~X['A0_rank'].between(1, 5)).sum())
            verdict[p][a] = dict(d=mean, lo=lo, g1=g1, l1=l1, newwrong=newwrong, top5_new=top5_new)
            print(f'   {a:4s} final-slot dMRR {mean:+.4f} [{lo:+.4f}, {hi:+.4f}] | channel dMRR {ch:+.4f} [{chlo:+.4f}, {chhi:+.4f}]'
                  f' | rank-1 +{g1}/-{l1} | new wrong promotions {newwrong} ({newwrong / N_TOTAL[p]:.2%}) | truth newly in channel top-5 {top5_new}'
                  f' | pass-2 secs median {X.secs.median():.1f}')
    print('\nPRE-REGISTERED VERDICT (RULE_expA182.txt)')
    if not (verdict['H']['gate0'] and verdict['N']['gate0']):
        print('NO READING: harness parity / coverage failed -> fix the harness, nothing is concluded'); return
    if verdict['N']['A2']['top5_new'] < 10:
        print('CLOSE: fewer than 10 NP truths newly reach channel top-5 even with the full window'); return
    for a in ARMS:
        n, h = verdict['N'][a], verdict['H'][a]
        ok = (n['d'] >= 0.002 and n['lo'] > 0 and h['d'] > 0 and h['lo'] > -0.001
              and all(v['newwrong'] <= 0.005 * N_TOTAL[k] and v['l1'] <= v['g1'] for k, v in (('N', n), ('H', h))))
        print(f'   {a}: {"PASS" if ok else "fail"}')
        if ok:
            print(f'PASS -> arm {a} goes to the runtime gate and one child (c078b-a + {a})'); return
    print('FAIL -> PC_N1 closed (no other N1 values, no retuning)')


if __name__ == '__main__':
    main(sys.argv[1:])
