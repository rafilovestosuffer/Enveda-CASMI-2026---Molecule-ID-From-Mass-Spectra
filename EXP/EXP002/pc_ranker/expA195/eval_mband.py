"""expA195 reading (rule D-2026-11-08-04). Run after downloading both kernel outputs:
    python EXP/EXP002/pc_ranker/expA195/eval_mband.py <dir_H0> <dir_H1>
Slot proxy, bootstrap and gate quantities are expA182's (eval_pcn1.py), with A1 (production PC_N1 15,000) as the base."""
import glob, os, sys, json, numpy as np, pandas as pd

MAIN = os.environ.get('MAIN', 'C:/Users/Rafi/Desktop/ENVEDA-CASMI')
ARMS = ['M45', 'M3']                                    # preference order (wider band first)
BANDS = {'M45': 4.5, 'M3': 3.0}
S_TAU, POP_TAU, REL_TH, REL_PROMO = 6.0, 5.0, 600.0, 150.0
SLOTS_AGG, SLOTS_GEN = [2, 4, 6, 8, 10], [4, 8, 12, 16, 20]
N_H = 1200
REF = MAIN + '/reports/val/enveda-exp002-fwd-hold-h180/mols.parquet'


def final_rr(M, a):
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
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def main(dirs):
    M = pd.concat([pd.read_parquet(f) for d in dirs for f in glob.glob(f'{d}/**/*_meta.parquet', recursive=True)]).drop_duplicates('mid')
    hm = set(pd.read_parquet(REF, columns=['mid']).mid)
    X = M[M.mid.isin(hm)].copy()
    ref = pd.read_parquet(REF, columns=['mid', 'truth_in_short', 'truth_in_window']).drop_duplicates('mid')   # as expA182 for H
    J = X.merge(ref, on='mid', suffixes=('', '_ref'))
    par = float((J.par_in_short == J.truth_in_short).mean()); parw = float((J.truth_in_window == J.truth_in_window_ref).mean())
    g0 = par >= 0.99 and parw >= 0.99 and len(X) >= 0.98 * N_H
    out = dict(molecules=len(X), parity_in_short=par, parity_in_window=parw, gate0=g0)
    tw = X[X.truth_in_window.astype(bool)]
    out['truths_in_window'] = int(len(tw))
    for a, b in BANDS.items():
        out[f'truth_out_of_band_{a}'] = int((tw.truth_dppm > b).sum())
    rr1, pr1 = final_rr(X, 'A1')
    out['A1_vs_A0'] = boot(rr1 - final_rr(X, 'A0')[0], N_H)
    for a in ARMS:
        rr, pr = final_rr(X, a)
        mean, lo, hi = boot(rr - rr1, N_H)
        g1 = int(((rr == 1) & (rr1 < 1)).sum()); l1 = int(((rr1 == 1) & (rr < 1)).sum())
        newwrong = int((pr & ~pr1 & (X[f'{a}_rank'] != 1).values).sum())
        top5_new = int((X[f'{a}_rank'].between(1, 5) & ~X['A1_rank'].between(1, 5)).sum())
        top5_lost = int((~X[f'{a}_rank'].between(1, 5) & X['A1_rank'].between(1, 5)).sum())
        out[a] = dict(d=mean, lo=lo, hi=hi, rank1_gain=g1, rank1_loss=l1, new_wrong_promotions=newwrong,
                      truth_new_top5=top5_new, truth_lost_top5=top5_lost)
    print(json.dumps(out, indent=1))
    print('\nPRE-REGISTERED VERDICT (D-2026-11-08-04)')
    if not g0:
        print('NO READING: harness parity / coverage failed'); return
    for a in ARMS:
        v = out[a]
        ok = v['d'] > 0 and v['lo'] > 0 and v['rank1_loss'] <= v['rank1_gain'] and v['new_wrong_promotions'] <= 0.005 * N_H
        print(f'   {a}: {"PASS" if ok else "fail"}')
        if ok:
            print(f'PASS -> band {BANDS[a]} ppm goes into the PubChem channel of Pick B (one child, runtime check)'); return
    print('FAIL -> PubChem mass band closed (no other bands, no retuning)')


if __name__ == '__main__':
    main(sys.argv[1:])
