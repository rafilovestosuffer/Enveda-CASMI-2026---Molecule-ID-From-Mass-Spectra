"""expA187 (D-2026-10-29-04): provenance demotion measured on the existing panel lists.

Public-spectra set = InChIKey14 with any train.parquet row whose ingest_lib is not an Enveda library. P2 moves those
candidates below all others (order kept inside each group), rank 1 fixed; ALL (rank 1 may move) is post-hoc.
Lists: reports/val/fiora/lists.pkl (expA178 / expA185 lists; H, N_lib, N_dbdrop).
    python EXP/EXP002/prov/eval_prov.py
"""
import importlib.util
import json
import pickle
from pathlib import Path

import numpy as np
import pyarrow.compute as pc
import pyarrow.dataset as pds

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('mfl', ROOT / 'EXP/EXP002/mfl/eval_mfl.py')
MFL = importlib.util.module_from_spec(_s); _s.loader.exec_module(MFL)
OUT = ROOT / 'reports/val/prov'
ENVEDA = ['enveda-180', 'enveda-np-examples']
B, SEED = 10000, 187


def public_set():
    t = pds.dataset(str(ROOT / 'data/raw/train.parquet')).to_table(
        columns=['inchikey14'], filter=~pc.field('ingest_lib').isin(ENVEDA))
    return set(pc.unique(t.column('inchikey14')).to_pylist())


def demote(x, pub, keep_top):
    n = len(x['keys']); head = [0] if keep_top and n else []
    rest = [i for i in range(n) if i not in head]
    return np.asarray(head + [i for i in rest if x['keys'][i] not in pub] + [i for i in rest if x['keys'][i] in pub])


def ci(d):
    rng = np.random.default_rng(SEED); n = len(d)
    m = d[rng.integers(0, n, (B, n))].mean(1)
    return [round(float(np.quantile(m, .05)), 4), round(float(np.quantile(m, .95)), 4)]


def reading(xs, order):
    b = np.asarray([MFL.rr(np.arange(len(x['keys'])), x) if x else 0.0 for x in xs])
    r = np.asarray([MFL.rr(order(x), x) if x else 0.0 for x in xs])
    d = r - b
    return dict(n=len(d), base=round(float(b.mean()), 4), d=round(float(d.mean()), 4), ci90=ci(d),
                wins=int((d > 0).sum()), losses=int((d < 0).sum()),
                top1_wins=int(((r == 1) & (b < 1)).sum()), top1_losses=int(((b == 1) & (r < 1)).sum()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pub = public_set()
    lists = pickle.loads((ROOT / 'reports/val/fiora/lists.pkl').read_bytes())
    res = dict(n_public_ik14=len(pub))
    for panel, xs in lists.items():
        ok = [x for x in xs if x]
        res[panel] = dict(
            share_public_cands=round(float(np.mean([k in pub for x in ok for k in x['keys']])), 4),
            share_public_rank1=round(float(np.mean([x['keys'][0] in pub for x in ok if x['keys']])), 4),
            truth_public=int(sum(any(t and k in pub for k, t in zip(x['keys'], x['truth'])) for x in ok)),
            P2=reading(xs, lambda x: demote(x, pub, True)), ALL_posthoc=reading(xs, lambda x: demote(x, pub, False)))
    h, nl, nd = res['H']['P2'], res['N_lib']['P2'], res['N_dbdrop']['P2']
    res['verdict'] = dict(H=bool(h['d'] >= 0.005 and h['ci90'][0] > 0), N_lib=bool(nl['d'] >= -0.010),
                          N_dbdrop=bool(nd['d'] >= -0.010))
    res['verdict']['BUILD_CHILD'] = all(res['verdict'].values())
    (OUT / 'eval_prov.json').write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
