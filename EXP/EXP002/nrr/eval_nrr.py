"""expA176 offline evaluation of a neural rerank (NRR) model on our held-out panels (D-2026-10-25-04).

H (HOLD-180, 1,200 enveda-180-only molecules, `reports/val/enveda-exp002-fwd-hold-h180`): PubChem window, base order =
  cross z(prod) + z(ICE) + z(GLACIER) + z(E1) (the forward-model composite, ~ production), cut to 25 unique keys; the NRR is
  fused AFTER that order exactly as in child-078 (RRF: 1/(3 + base rank) + w/(3 + neural rank)).
N (NPX, the 250 organizer enveda-np-examples; `npx-lib-full` = library visible, `npx-dbdrop-full` = truth removed from the
  databases): the pipeline's final 25 lists, same RRF.
Every molecule of both panels was held out of the own-NRR training (EXP/EXP002/nrr/holdout_ik14.txt); sanpier's public
model has seen all of them (code-path check only). Weights / model are chosen on H, confirmed on N (pre-registered).
    python EXP/EXP002/nrr/eval_nrr.py --bundle DIR --ckpt FILE --tag NAME [--panels H,N]
Writes reports/val/nrr/eval_<tag>.json.
"""
import argparse
import importlib.util
import json
import sys
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.append(str(ROOT / '.venv/Lib/site-packages'))   # RDKit from the project venv (torch from the base Python)
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as pds
import torch
from rdkit import RDLogger
RDLogger.DisableLog('rdApp.*')
from src.metric import smiles_to_inchikey14

H_DIR = ROOT / 'reports/val/enveda-exp002-fwd-hold-h180'
TRAIN = ROOT / 'data/raw/train.parquet'
WEIGHTS = [0.0, 0.05, 0.1, 0.15, 0.25, 0.4, 0.6, 1.0, 2.0]
_s = importlib.util.spec_from_file_location('fhe', ROOT / 'EXP/EXP002/harness/fwd_hold_eval.py')
FHE = importlib.util.module_from_spec(_s); _s.loader.exec_module(FHE)


def load_model(bundle, ckpt):
    pk = '_nrr_eval'; p = types.ModuleType(pk); p.__path__ = [str(bundle)]; sys.modules[pk] = p
    for n in ('features', 'model'):
        sp = importlib.util.spec_from_file_location(f'{pk}.{n}', Path(bundle) / f'{n}.py')
        m = importlib.util.module_from_spec(sp); sys.modules[sp.name] = m; sp.loader.exec_module(m)
    cfg = json.loads((Path(bundle) / 'config.json').read_text())
    model = sys.modules[f'{pk}.model'].SpectrumCandidateModel(cfg)
    model.load_state_dict(torch.load(ckpt, map_location='cpu', weights_only=True)['state_dict']); model.eval()
    return model, sys.modules[f'{pk}.features'], cfg


class Scorer:
    def __init__(self, bundle, ckpt):
        self.model, self.feat, self.cfg = load_model(bundle, ckpt); self.fpc = {}

    @torch.inference_mode()
    def __call__(self, spectra: pd.DataFrame, smiles: list) -> np.ndarray | None:
        """Mean over the molecule's spectra of cos / T + w_fp * fp-agreement (sanpier neural_scores.py); NaN = no score."""
        f, cfg = self.feat, self.cfg
        rec = []
        for r in spectra.itertuples(index=False):
            try:
                pk, n = f.peaks(r.ms2_mzs, r.ms2_normalized_intensities, r.precursor_mz, cfg['max_peaks'])
                if n < cfg['min_peaks']:
                    continue
                me, ad = f.metadata(r.precursor_mz, r.adduct, r.ionization_mode, r.collision_energy_ev)
                rec.append((pk, n, me, ad))
            except (ValueError, TypeError):
                continue
        if not rec:
            return None
        fps, ok = [], []
        for s in smiles:
            if s not in self.fpc:
                try:
                    self.fpc[s] = f.structure(s, cfg['fp_bits'])[-1]
                except Exception:
                    self.fpc[s] = None
            ok.append(self.fpc[s] is not None)
            fps.append(self.fpc[s] if self.fpc[s] is not None else np.zeros(cfg['fp_bits'], np.uint8))
        F = torch.tensor(np.stack(fps), dtype=torch.float32)
        M = self.model.encode_molecules(F)
        Z, P = self.model.encode_spectra(torch.tensor(np.stack([v[0] for v in rec])), torch.tensor([v[1] for v in rec]),
                                         torch.tensor(np.stack([v[2] for v in rec])), torch.tensor([v[3] for v in rec]))
        comb = (Z @ M.T).numpy() / cfg['temperature'] + cfg['fp_score_weight'] * (P @ F.T / cfg['fp_bits']).numpy()
        out = comb.mean(0).astype(float)
        out[~np.asarray(ok)] = np.nan
        return out


def rrf_order(n, neural, w, off=3.0):
    """Base order 0..n-1 fused with neural ranks; unscored candidates (NaN) rank last on the neural side."""
    if w == 0 or neural is None or not np.isfinite(neural).any():
        return np.arange(n)
    s = np.where(np.isfinite(neural), neural, -np.inf)
    o = np.argsort(-s, kind='stable'); r = np.empty(n, int); r[o] = np.arange(1, n + 1)
    return np.argsort(-(1 / (off + np.arange(1, n + 1)) + w / (off + r)), kind='stable')


def ci(d, B=2000, seed=0):
    rng = np.random.default_rng(seed); n = len(d)
    m = np.array([d[rng.integers(0, n, n)].mean() for _ in range(B)])
    return [round(float(np.quantile(m, .05)), 4), round(float(np.quantile(m, .95)), 4)]


def summarize(rr: dict, n_scored: int) -> dict:
    b = rr[0.0]
    out = dict(n=len(b), scored=n_scored, base_mrr=round(float(b.mean()), 4), base_top1=int((b == 1).sum()), by_w={})
    for w, r in rr.items():
        if w == 0.0:
            continue
        d = r - b
        out['by_w'][str(w)] = dict(mrr=round(float(r.mean()), 4), d=round(float(d.mean()), 4), ci90=ci(d),
                                   top1=int((r == 1).sum()), wins=int((d > 0).sum()), losses=int((d < 0).sum()))
    return out


def spectra_by(ik14s: set, libs: set | None) -> dict:
    d = pds.dataset(str(TRAIN))
    flt = pc.field('inchikey14').isin(sorted(ik14s))
    if libs:
        flt = flt & pc.field('ingest_lib').isin(sorted(libs))
    t = d.to_table(filter=flt, columns=['ingest_lib', 'inchikey14', 'ms2_mzs', 'ms2_normalized_intensities', 'precursor_mz',
                                         'adduct', 'ionization_mode', 'collision_energy_ev']).to_pandas()
    return {k: g for k, g in t.groupby('inchikey14', sort=False)}


def panel_h(score) -> dict:
    mols = pd.read_parquet(H_DIR / 'mols.parquet').sort_values('sel_rank').reset_index(drop=True)
    C = pd.read_parquet(H_DIR / 'cands.parquet')
    counts = {m: json.loads(s) for m, s in zip(mols.mid, mols.adduct_counts)}
    models = FHE.load_models(H_DIR, counts)
    lists = FHE.build_lists(C, mols, models, 'prod', 'is_truth_taut')
    spec = spectra_by(set(mols.ik14), {'enveda-180'})
    W = {'ice': 1.0, 'gl': 1.0, 'e1': 1.0}
    rr = {w: np.zeros(len(lists)) for w in WEIGHTS}; ns = 0
    for j, (L, ik) in enumerate(zip(lists, mols.ik14)):
        if not L['n']:
            continue
        o = FHE.order_cross(L['base'], [(L['mv'][k], w) for k, w in W.items() if k in L['mv']])
        smis = C[(C.mid == L['mid']) & (C.rank_prod < FHE.TOPK)].sort_values('rank_prod').smiles.tolist()
        assert len(smis) == L['n']
        # cut the composite order to the first 25 unique keys (what a submission would hold), then rerank those 25
        keep, seen = [], set()
        for i in o:
            k = L['keys'][i] if L['keys'][i] is not None else ('_row', i)
            if k in seen:
                continue
            seen.add(k); keep.append(i)
            if len(keep) == 25:
                break
        keep = np.asarray(keep)
        g = spec.get(ik)
        neural = score(g, [smis[i] for i in keep]) if g is not None else None
        ns += neural is not None
        if (j + 1) % 100 == 0:
            print('H', j + 1, 'molecules', flush=True)
        for w in WEIGHTS:
            o2 = keep[rrf_order(len(keep), neural, w)]
            rr[w][j] = FHE.rr_of(o2, L['truth'], L['keys'], 25)
    return summarize(rr, ns)


def panel_n(score, which) -> dict:
    lab = pd.read_csv(ROOT / 'reports/val/npx_contract/val_labels.csv')
    man = pd.read_parquet(ROOT / 'reports/val/npx_contract/query_manifest.parquet')
    sub = pd.read_csv(ROOT / f'reports/val/enveda-exp002-npx-{which}-full/submission.csv', dtype=str, keep_default_na=False)
    d = pds.dataset(str(TRAIN))
    t = d.to_table(filter=pc.field('ingest_lib') == 'enveda-np-examples').to_pandas().reset_index(drop=True)
    assert len(t) == len(man) and (t.inchikey14.values[man.np_source_row.values] == man.inchikey14.values).all()
    q = {m: t.iloc[g.np_source_row.values] for m, g in man.groupby('molecule_id', sort=False)}
    truth = dict(zip(lab.molecule_id, lab.metric_key))
    keyc = {}
    rr = {w: np.zeros(len(sub)) for w in WEIGHTS}; ns = 0
    for j, (m, v) in enumerate(zip(sub.molecule_id, sub.smiles)):
        c = v.split(';')[:25]
        for s in c:
            if s not in keyc:
                keyc[s] = smiles_to_inchikey14(s)
        neural = score(q[m], c) if m in q else None
        ns += neural is not None
        for w in WEIGHTS:
            o = [c[i] for i in rrf_order(len(c), neural, w)]
            r = next((1.0 / (p + 1) for p, s in enumerate(o) if keyc[s] == truth[m]), 0.0)
            rr[w][j] = r
    return summarize(rr, ns)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bundle', required=True); ap.add_argument('--ckpt', required=True); ap.add_argument('--tag', required=True)
    ap.add_argument('--panels', default='H,N')
    a = ap.parse_args()
    torch.set_num_threads(4)
    score = Scorer(a.bundle, a.ckpt); res = dict(tag=a.tag, ckpt=a.ckpt, weights=WEIGHTS)
    t0 = time.time()
    if 'H' in a.panels:
        res['H'] = panel_h(score); print('H', json.dumps(res['H']), f'{time.time() - t0:.0f}s', flush=True)
    if 'N' in a.panels:
        for w in ('lib', 'dbdrop'):
            res[f'N_{w}'] = panel_n(score, w); print(f'N_{w}', json.dumps(res[f'N_{w}']), f'{time.time() - t0:.0f}s', flush=True)
    out = ROOT / 'reports/val/nrr'; out.mkdir(parents=True, exist_ok=True)
    (out / f'eval_{a.tag}.json').write_text(json.dumps(res, indent=1))
    print('written', out / f'eval_{a.tag}.json')


if __name__ == '__main__':
    main()
