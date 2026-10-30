"""D-2026-10-31-03 displacement check for child-082 (truth kept in the pool; arms A0 and A1), read on the laptop:
    python tmp/classmix/kernel_pcn1/eval_pcn1_disp.py <dir_N0> <dir_N1>
PASS iff the molecules where A1 promotes its channel rank 1 to slot 1 and A0 does not are <= 0.5 % of the 2,818-molecule
N panel (<= 14); a promotion whose channel rank 1 is the truth itself (an alternate key of a pool structure) is not a
displacement, as in expA182's new-wrong-promotion count. Validity (else NO READING): expA182's Gate 0 parity on the
panel, >= 98 % of the 1,383 run molecules returned, and the truth reaching the channel for <= 1 % of them (it is a pool
key, so the channel should skip it)."""
import glob, sys
import numpy as np, pandas as pd

S_TAU, POP_TAU, REL_PROMO = 6.0, 5.0, 150.0           # c078b-a gate constants, as in eval_pcn1.py
N_TOTAL, N_RUN, LIMIT = 2818, 1383, 14
REF = 'reports/val/pc_dump_all/*_meta.parquet'


def promoted(M, a):
    rel = (M[f'{a}_fz_top'] - M['best_pool_fz']).where(np.isfinite(M['best_pool_fz']), 1e9).fillna(-1e9)
    return (((M[f'{a}_S'] > S_TAU) & (M[f'{a}_top_pop'] >= POP_TAU)) | (rel > REL_PROMO)).values


def main(dirs):
    M = pd.concat([pd.read_parquet(f) for d in dirs for f in glob.glob(f'{d}/*_meta.parquet')]).drop_duplicates('mid')
    ref = pd.concat([pd.read_parquet(f, columns=['mid', 'truth_in_short', 'truth_in_window']) for f in glob.glob(REF)]).drop_duplicates('mid')
    J = M.merge(ref, on='mid', suffixes=('', '_ref'))
    par = (J.par_in_short == J.truth_in_short).mean(); parw = (J.truth_in_window == J.truth_in_window_ref).mean()
    reached = int(((M['A0_rank'].fillna(0) > 0) | (M['A1_rank'].fillna(0) > 0)).sum())
    print(f'molecules {len(M)} of {N_RUN} | parity in_short {par:.4f} | parity in_window {parw:.4f} | '
          f'truth reached the channel {reached} (validity: <= 1 %)')
    p0, p1 = promoted(M, 'A0'), promoted(M, 'A1')
    new = int((p1 & ~p0 & (M['A1_rank'].fillna(0).values != 1)).sum()); lost = int((p0 & ~p1).sum())
    both = p0 & p1
    swapped = int((both & (M['A0_top5'].str.split(';').str[0] != M['A1_top5'].str.split(';').str[0]).values).sum())
    print(f'A0 promotions {int(p0.sum())} | A1 promotions {int(p1.sum())} | A1-only (new displacements) {new} '
          f'({new / N_TOTAL:.2%} of {N_TOTAL}) | A0-only {lost} | both, different candidate {swapped}')
    print('\nPRE-REGISTERED VERDICT (D-2026-10-31-03)')
    if not (par >= 0.99 and parw >= 0.99 and len(M) >= 0.98 * N_RUN and reached <= 0.01 * len(M)):
        print('NO READING: parity, coverage or truth-in-pool check failed -> fix the harness, nothing is concluded')
    elif new <= LIMIT:
        print(f'PASS: {new} <= {LIMIT} new displacements -> condition (2) for child-082 as base holds')
    else:
        print(f'FAIL: {new} > {LIMIT} new displacements -> PC_N1 15,000 stays out of both final picks (no A1c, no retuning)')


if __name__ == '__main__':
    main(sys.argv[1:])
