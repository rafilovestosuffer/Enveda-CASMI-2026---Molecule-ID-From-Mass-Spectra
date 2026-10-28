"""expA185 (D-2026-10-29-01): read FIORA-OS scores into expA178's integration and apply the pre-registered rule.

Inputs: reports/val/fiora/lists.pkl (prep_fiora.py) and reports/val/fiora/scores.json (Colab job.py).
Decision value a = 1.0 only; a = 0.5 / 2 and the formula-free global blend are post-hoc.
    python EXP/EXP002/fiora/eval_fiora.py
"""
import importlib.util
import json
import pickle
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
_s = importlib.util.spec_from_file_location('mfl', ROOT / 'EXP/EXP002/mfl/eval_mfl.py')
MFL = importlib.util.module_from_spec(_s); _s.loader.exec_module(MFL)
OUT = ROOT / 'reports/val/fiora'
B, SEED = 10000, 185


def ci(d):
    rng = np.random.default_rng(SEED); n = len(d)
    m = d[rng.integers(0, n, (B, n))].mean(1)
    return [round(float(np.quantile(m, .05)), 4), round(float(np.quantile(m, .95)), 4)]


def order_global(x, a):
    n = len(x['keys']); base = -np.log(np.arange(1, n + 1))
    if np.isfinite(x['mfl']).sum() < 2:
        return np.arange(n)
    return np.argsort(-(MFL.z(base) + a * MFL.z(x['mfl'])), kind='stable')


def reading(xs, order, sel=None):
    keep = [i for i, x in enumerate(xs) if sel is None or (x is not None and sel(x))]
    b = np.asarray([MFL.rr(np.arange(len(xs[i]['keys'])), xs[i]) if xs[i] else 0.0 for i in keep])
    r = np.asarray([MFL.rr(order(xs[i]), xs[i]) if xs[i] else 0.0 for i in keep])
    d = r - b
    return dict(n=len(d), base=round(float(b.mean()), 4), d=round(float(d.mean()), 4), ci90=ci(d),
                top1_wins=int(((r == 1) & (b < 1)).sum()), top1_losses=int(((b == 1) & (r < 1)).sum()),
                wins=int((d > 0).sum()), losses=int((d < 0).sum()))


def main():
    lists = pickle.loads((OUT / 'lists.pkl').read_bytes())
    scores = json.loads((OUT / 'scores.json').read_text())
    res = {}
    for panel, xs in lists.items():
        cov = [0, 0]
        for x in xs:
            if x is None:
                continue
            s = scores.get(x['mid'], {})
            x['mfl'] = np.asarray([np.nan if s.get(c) is None else s[c] for c in x['smiles']], float)
            cov[0] += int(np.isfinite(x['mfl']).sum()); cov[1] += len(x['smiles'])
        out = dict(coverage=f'{cov[0]}/{cov[1]}', primary=reading(xs, lambda x: MFL.order_within(x, 1.0)),
                   posthoc={f'a{a}': reading(xs, lambda x, a=a: MFL.order_within(x, a)) for a in (0.5, 2.0)})
        out['posthoc']['global_a1'] = reading(xs, lambda x: order_global(x, 1.0))
        for p in ('pos', 'neg', 'mixed'):
            out['posthoc'][f'pol_{p}'] = reading(xs, lambda x: MFL.order_within(x, 1.0), lambda x, p=p: x['pol'] == p)
        if panel != 'H':
            out['no_msnlib_truth'] = reading(xs, lambda x: MFL.order_within(x, 1.0), lambda x: not x['msnlib'])
        res[panel] = out
    h, nd = res['H']['primary'], res['N_dbdrop']['primary']
    A = h['d'] >= 0.010 and h['ci90'][0] > 0 and h['top1_wins'] >= 1.3 * max(h['top1_losses'], 1)
    Bg = nd['d'] >= -0.002
    res['verdict'] = dict(A=bool(A), B=bool(Bg), PASS=bool(A and Bg))
    (OUT / 'eval_fiora.json').write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, json.dumps(v if k == 'verdict' else {'coverage': v['coverage'], 'primary': v['primary']}), flush=True)


if __name__ == '__main__':
    main()
