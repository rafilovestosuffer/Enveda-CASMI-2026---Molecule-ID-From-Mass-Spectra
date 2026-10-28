"""expA184 deploy cell DRAFT (D-2026-10-28-05; plan sec. 4 / 5 K6). Not wired into any child: used only after S3 PASS,
as an overlay on child-078b-a's final lists (after its cell 57), reading the public P1 dataset
(rhrhrhrhrh/enveda-nis-isomer-ranker: nis/ code + frag_v7c + model.pt + freeze.json + seen sets + selftest.json).

What it does per molecule of the final submission:
  - skips lists whose engine-1 library max >= 0.9 (as expA178 / expA181);
  - FRAGX score of each of the 25 candidates (mean logit over the molecule's first <= 8 spectra, packed like S0);
  - the fixed blend: inside each same-formula group of size >= 2, order by z(-log rank) + z(model), the group's slots
    kept, candidates whose metric key is in a FREEZE class (freeze.json + seen sets) left in place;
  - strict mode (default on): any exception, a self-test Pearson r < 0.999 on the 3 shipped molecules, or < 95 % of the
    eligible lists scored raises instead of silently falling back; off: the list stays in its base order.
  - writes a health sidecar /kaggle/working/nis_health.json (counts, fallbacks, self-test r, seconds).
The ordering code is a copy of eval_rrf.order_within + eval_mfl.z (the cell must not depend on repo paths).

    import cell_nis; final = cell_nis.apply(final, test_df, keys_fn=score_key, strict=True)
    final: {molecule_id: {'smiles': [25 SMILES in base order], 'lib': float (engine-1 library max, NaN if none)}}
"""
import glob
import importlib.util
import json
import os
import sys
import time

import numpy as np

STRICT_MIN_SCORED = 0.95
SELFTEST_R = 0.999
LIB_SKIP = 0.9


def _root():
    hits = sorted(glob.glob('/kaggle/input/**/nis_deploy.json', recursive=True), key=len)
    if not hits:
        raise FileNotFoundError('nis_deploy.json (P1 dataset) not attached')
    return os.path.dirname(hits[0])


def _load(root, name, rel):
    if name in sys.modules:
        return sys.modules[name]
    s = importlib.util.spec_from_file_location(name, os.path.join(root, rel)); m = importlib.util.module_from_spec(s)
    sys.modules[name] = m; s.loader.exec_module(m)
    return m


def _z(v):
    ok = np.isfinite(v); out = np.zeros(len(v))
    if ok.sum() >= 2 and v[ok].std() > 0:
        out[ok] = (v[ok] - v[ok].mean()) / v[ok].std()
    return out


def order_within(forms, s, frozen, wb=1.0):
    n = len(forms); base = -np.log(np.arange(1, n + 1)); order = np.arange(n); groups = {}
    for i, f in enumerate(forms):
        groups.setdefault(f, []).append(i)
    for f, idx in groups.items():
        idx = np.asarray([i for i in idx if not frozen[i]])
        if f is None or len(idx) < 2 or np.isfinite(s[idx]).sum() < 2:
            continue
        sc = wb * _z(base[idx]) + _z(s[idx])
        order[idx] = idx[np.argsort(-sc, kind='stable')]
    return order


class Scorer:
    def __init__(self, root=None, device=None):
        import torch
        import pandas as pd
        self.root = root or _root()
        os.environ.setdefault('NUMBA_CACHE_DIR', '/kaggle/working/numba_cache')
        cfg = json.load(open(os.path.join(self.root, 'nis_deploy.json')))
        self.BN = _load(self.root, 'build_nis', 'EXP/EXP002/nis/build_nis.py')
        self.MF = _load(self.root, 'model_fragx', 'EXP/EXP002/nis/model_fragx.py')
        self.dev = torch.device(device or ('cuda' if torch.cuda.is_available() else 'cpu'))
        self.model = self.MF.FragX().to(self.dev)
        sd = torch.load(os.path.join(self.root, cfg['model']), map_location=self.dev, weights_only=False)['state_dict']
        self.model.load_state_dict(sd); self.model.eval()
        fz = json.load(open(os.path.join(self.root, cfg['freeze'])))
        frozen = set()
        for c in fz['frozen_classes']:
            t = pd.read_parquet(os.path.join(self.root, cfg[c]))
            frozen |= set(t.key.dropna()) | set(t.ik14.dropna())
        self.frozen = frozen

    def score(self, spectra_rows, smiles):
        """spectra_rows: DataFrame rows of one molecule (competition columns); returns 25 floats (NaN = no score)."""
        import torch
        recs = []
        for r in spectra_rows.itertuples(index=False):
            rec = self.BN.spec_record(r.ms2_mzs, r.ms2_normalized_intensities, float(r.precursor_mz), r.adduct,
                                      r.ionization_mode, getattr(r, 'collision_energy_ev', None))
            if rec is not None:
                recs.append(rec)
            if len(recs) == self.BN.MAX_SPEC:
                break
        if not recs:
            return np.full(len(smiles), np.nan)
        st = self.BN.store_arrays(self.BN.featurize_many(smiles)); sp = self.BN.spec_arrays(recs)
        cand = np.where(st['valid'] > 0, np.arange(len(smiles)), -1)
        b = self.MF.make_batch(st, sp, [(np.arange(len(recs)), cand)], len(smiles))
        with torch.no_grad(), torch.autocast(device_type=self.dev.type, dtype=torch.float16, enabled=self.dev.type == 'cuda'):
            s = self.model(self.MF.to_device(b, self.dev)).float().cpu().numpy()[0].astype(float)
        s[~np.isfinite(s)] = np.nan
        return s

    def selftest(self, test_df_like=None):
        """Pearson r of the 3 shipped molecules' scores vs the offline scores in selftest.json."""
        import pandas as pd
        st = json.load(open(os.path.join(self.root, 'selftest.json')))
        a, b = [], []
        for m in st['molecules']:
            rows = pd.DataFrame(m['spectra'])
            s = self.score(rows, m['smiles']); ok = np.isfinite(s) & np.isfinite(m['scores'])
            a += list(s[ok]); b += list(np.asarray(m['scores'], float)[ok])
        return float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 else float('nan')


def apply(final, test_df, keys_fn, strict=True, out_json='/kaggle/working/nis_health.json'):
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    t0 = time.time()
    H = dict(n_lists=len(final), skipped_lib=0, eligible=0, scored=0, fallback=0, errors=[], selftest_r=None, frozen=0)
    try:
        sc = Scorer(); H['selftest_r'] = round(sc.selftest(), 5)
        if not H['selftest_r'] >= SELFTEST_R:
            raise RuntimeError(f'selftest r {H["selftest_r"]} < {SELFTEST_R}')
    except Exception as e:
        H['errors'].append(repr(e)[:300]); json.dump(H, open(out_json, 'w'), indent=1)
        if strict:
            raise
        return final
    by_mol = {m: g for m, g in test_df.groupby('molecule_id', sort=False)}
    out = {}
    for mid, x in final.items():
        smi = list(x['smiles'])
        if np.isfinite(x.get('lib', np.nan)) and x['lib'] >= LIB_SKIP:
            H['skipped_lib'] += 1; out[mid] = x; continue
        H['eligible'] += 1
        try:
            forms = []
            for s in smi:
                m = Chem.MolFromSmiles(s); forms.append(CalcMolFormula(m) if m is not None else None)
            s = sc.score(by_mol[mid], smi)
            frozen = np.array([keys_fn(v) in sc.frozen for v in smi], bool); H['frozen'] += int(frozen.sum())
            o = order_within(forms, s, frozen)
            out[mid] = dict(x, smiles=[smi[i] for i in o]); H['scored'] += int(np.isfinite(s).sum() >= 2)
        except Exception as e:
            H['fallback'] += 1; H['errors'].append(f'{mid}: {repr(e)[:200]}'); out[mid] = x
            if strict:
                json.dump(H, open(out_json, 'w'), indent=1); raise
    H['scored_share'] = round(H['scored'] / max(H['eligible'], 1), 4); H['secs'] = round(time.time() - t0, 1)
    json.dump(H, open(out_json, 'w'), indent=1)
    print('cell_nis health', json.dumps({k: v for k, v in H.items() if k != 'errors'}), flush=True)
    if strict and H['scored_share'] < STRICT_MIN_SCORED:
        raise RuntimeError(f'cell_nis scored only {H["scored_share"]:.1%} of eligible lists (< 95 %)')
    return out
