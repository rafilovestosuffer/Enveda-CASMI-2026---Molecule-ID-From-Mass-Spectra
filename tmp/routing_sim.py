"""expA167 (local): class-3 routing policies simulated on engine 1's OOF lists (sim1x, top-50 keys + raw scores).
generated(k) = k not in the 710,701-structure pool, or (regime c3 and k = the removed truth). Gate = raw top-1 < 1.5 AND
library match < 0.8 (child-059's). Policies change only gated queries; MRR@25 per regime, then hidden-test weights."""
import numpy as np, pandas as pd
q = pd.read_parquet('external/sim1x_oof/sim1x_oof_np_nplib.parquet')
pool = set(pd.read_parquet('data/external/v2pool/pool_meta.parquet', columns=['key']).key.astype(str))
W = {'c1': 0.28, 'c2': 0.20, 'c3': 0.52}
def rr(rank):
    return 1.0 / rank if 1 <= rank <= 25 else 0.0
rows = []
for r in q.itertuples(index=False):
    keys = [str(k) for k in r.keys50]; sc = np.asarray(r.scores50, float)
    tr = int(r.truth_rank) if r.has_truth and r.truth_rank and r.truth_rank > 0 else 0
    tkey = keys[tr - 1] if 1 <= tr <= len(keys) else None
    gen = [(k not in pool) or (r.regime == 'c3' and k == tkey) for k in keys]
    raw1 = float(sc[0]) if len(sc) else np.nan
    gated = (raw1 < 1.5) and (float(r.lib_max) < 0.8)
    def rank_of(order):
        if tkey is None:
            return 0
        lst = [keys[i] for i in order]
        return lst.index(tkey) + 1 if tkey in lst else 0
    base = list(range(len(keys)))
    gi = [i for i in base if gen[i]]; ng = [i for i in base if not gen[i]]
    pol = {'P0_asis': base}
    if gated and gi:
        pol['P1_genfirst'] = gi + ng
        g1 = gi[0]
        rest = [i for i in base if i != g1]
        pol['P2_gen1_at1'] = [g1] + rest
        pol['P3_gen1_at2'] = rest[:1] + [g1] + rest[1:]
        pol['P5_gen2_at12'] = gi[:2] + [i for i in base if i not in gi[:2]]
        pol['P4_gen1_at1_s1'] = ([g1] + rest) if sc[g1] >= 1.0 else base
    out = dict(fold=r.fold, regime=r.regime, gated=gated, has_gen=bool(gi), gen_top1=bool(gen[0]) if keys else False)
    for name in ('P0_asis', 'P1_genfirst', 'P2_gen1_at1', 'P3_gen1_at2', 'P5_gen2_at12', 'P4_gen1_at1_s1'):
        out[name] = rr(rank_of(pol.get(name, base)))
    rows.append(out)
R = pd.DataFrame(rows)
P = ['P0_asis', 'P1_genfirst', 'P2_gen1_at1', 'P3_gen1_at2', 'P5_gen2_at12', 'P4_gen1_at1_s1']
for fold in ('np', 'nplib'):
    g = R[R.fold == fold]
    by = g.groupby('regime')[P].mean()
    gr = g.groupby('regime').gated.mean()
    print(f'== fold {fold}: gated share by regime', gr.round(3).to_dict())
    print(by.round(4).to_string())
    w = sum(W[k] * by.loc[k] for k in W)
    print('hidden-test weighted MRR:', ' '.join(f'{p} {w[p]:.4f} ({w[p] - w["P0_asis"]:+.4f})' for p in P))
