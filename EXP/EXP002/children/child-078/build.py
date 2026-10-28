"""child-078 (D-2026-10-25-03): child-064b r3 (our best public, 0.465) + sanpier's fixed neural rerank of the final 25.

The 25 Oct public frontier (0.466: sanpier/pubchem-neural025-lb-0-466, team best 0.466 on the board; gwey1025 the same lever)
is a 0.465 base + a reciprocal-rank fusion of the final list with a spectrum -> molecule contrastive model
(sanpier/casmi-spectrum-model-v1: trained from random weights on the competition train.parquet only, training code in the
dataset; dataset licence field 'unknown'). Order = argsort(-(1/(3 + base_rank) + 0.15/(3 + neural_rank))), weight 0.15 and
offset 3.0 fixed by the author (no tuning here). Candidate set unchanged; only molecules the pipeline processed (`te`) are
reordered; a molecule whose spectra or candidates fail keeps its order. The model files are checked against the author's
SHA-256 pins. The scoring code is sanpier's neural_scores.py / ranking.rrf_order logic, inlined. Everything else is
child-064b r3 byte-for-byte. Runs after child-064b's class-3 insert (the last list edit).
    .venv/Scripts/python.exe EXP/EXP002/children/child-078/build.py
Output: EXP/EXP002/kernels/c078_c064b_nrr015/.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/c064b_r3'
MODEL_DS = 'sanpier/casmi-spectrum-model-v1'
CELL = r'''# ---- child-078 (D-2026-10-25-03): sanpier's fixed neural rerank of the final 25 (weight 0.15, offset 3). After child-063.
import hashlib as _nhl, importlib.util as _nil, types as _nty, sys as _nsys
from pathlib import Path as _NP
N78_WEIGHT, N78_OFFSET = 0.15, 3.0
N78_PINS = {'features.py': 'a97ad9b3ab3711517864d56e497e1672cb29bb05683c72b52db9f9b0a17b1455',
            'model.py': '2547418857386d1c2513fd1ab6c70961e6a96e73d9d495bbfe3052197e69dc39',
            'config.json': '563fb2a2a81ca48ea094f9ab78c157a48a6e9a5503e85e6ce8f0fb3615c1cc03',
            'final_model.pt': '44436b2daec64373e66f9120dd2389c24fc83dd9430ebeeac18e3cb49dcb9642'}
_n78_strict = not bool(globals().get('IS_RERUN', True))
_n78b = None


def _n78_sha(p):
    h = _nhl.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(8 << 20), b''):
            h.update(b)
    return h.hexdigest()


def _n78_rrf(scores, weight, offset):
    """sanpier ranking.rrf_order: stable neural ranks fused with the baseline ranks 1..n."""
    s = np.asarray(scores, dtype=float)
    assert np.isfinite(s).all()
    n = len(s); base = np.arange(1, n + 1)
    o = np.argsort(-s, kind='stable'); r = np.empty(n, int); r[o] = np.arange(1, n + 1)
    return np.argsort(-(1 / (offset + base) + weight / (offset + r)), kind='stable')


try:
    import torch as _nt
    _n78b = open('submission.csv', 'rb').read()
    _nroots = [p.parent for p in _NP('/kaggle/input').rglob('final_model.pt') if (p.parent / 'config.json').is_file()]
    _nroots = [r for r in _nroots if all((r / k).is_file() and _n78_sha(r / k) == v for k, v in N78_PINS.items())]
    assert len(_nroots) == 1, f'neural bundle: {len(_nroots)} pinned matches'
    _nb = _nroots[0]
    _npk = '_casmi_n78'; _npm = _nty.ModuleType(_npk); _npm.__path__ = [str(_nb)]; _nsys.modules[_npk] = _npm
    for _nn in ('features', 'model'):
        _nsp = _nil.spec_from_file_location(_npk + '.' + _nn, _nb / (_nn + '.py'))
        _nmd = _nil.module_from_spec(_nsp); _nsys.modules[_nsp.name] = _nmd; _nsp.loader.exec_module(_nmd)
    _nfeat = _nsys.modules[_npk + '.features']
    _ncfg = json.loads((_nb / 'config.json').read_text())
    _ndev = 'cuda' if _nt.cuda.is_available() else 'cpu'
    _nmodel = _nsys.modules[_npk + '.model'].SpectrumCandidateModel(_ncfg).to(_ndev)
    _nmodel.load_state_dict(_nt.load(_nb / 'final_model.pt', map_location=_ndev, weights_only=True)['state_dict']); _nmodel.eval()
    _nq = {str(m): g for m, g in te.groupby('molecule_id', sort=False)}
    _ns = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _nrows, _nst, _nfpc = [], dict(processed=0, reranked=0, changed=0, changed_top1=0, failed=0), {}
    with _nt.inference_mode():
        for _nm, _nv in zip(_ns.molecule_id, _ns.smiles):
            _nc = _nv.split(';')
            if str(_nm) in _nq and len(_nc) > 1:
                _nst['processed'] += 1
                try:
                    _nrec = []
                    for _r in _nq[str(_nm)].itertuples(index=False):
                        try:
                            _pk, _n = _nfeat.peaks(_r.ms2_mzs, _r.ms2_normalized_intensities, _r.precursor_mz, _ncfg['max_peaks'])
                            if _n < _ncfg['min_peaks']:
                                continue
                            _me, _ad = _nfeat.metadata(_r.precursor_mz, _r.adduct, _r.ionization_mode, _r.collision_energy_ev)
                            _nrec.append((_pk, _n, _me, _ad))
                        except (ValueError, TypeError):
                            continue
                    if not _nrec:
                        raise ValueError('no usable spectra')
                    for _x in _nc:
                        if _x not in _nfpc:
                            _nfpc[_x] = _nfeat.structure(_x, _ncfg['fp_bits'])[-1]
                    _F = _nt.tensor(np.stack([_nfpc[_x] for _x in _nc]), device=_ndev, dtype=_nt.float32)
                    _M = _nmodel.encode_molecules(_F); _cos, _fps = [], []
                    for _st in range(0, len(_nrec), 64):
                        _bb = _nrec[_st:_st + 64]
                        _Z, _P = _nmodel.encode_spectra(_nt.tensor(np.stack([v[0] for v in _bb]), device=_ndev),
                                                        _nt.tensor([v[1] for v in _bb], device=_ndev, dtype=_nt.long),
                                                        _nt.tensor(np.stack([v[2] for v in _bb]), device=_ndev),
                                                        _nt.tensor([v[3] for v in _bb], device=_ndev, dtype=_nt.long))
                        _cos.append((_Z @ _M.T).cpu().numpy()); _fps.append((_P @ _F.T / _ncfg['fp_bits']).cpu().numpy())
                    _comb = np.concatenate(_cos) / _ncfg['temperature'] + _ncfg['fp_score_weight'] * np.concatenate(_fps)
                    assert np.isfinite(_comb).all()
                    _new = [_nc[i] for i in _n78_rrf(_comb.mean(0), N78_WEIGHT, N78_OFFSET)]
                    assert len(_new) == len(_nc) and set(_new) == set(_nc)
                    _nst['reranked'] += 1; _nst['changed'] += int(_new != _nc); _nst['changed_top1'] += int(_new[0] != _nc[0])
                    _nc = _new
                except (ValueError, TypeError):
                    _nst['failed'] += 1
            _nrows.append((_nm, ';'.join(_nc)))
    _nr = pd.DataFrame(_nrows, columns=['molecule_id', 'smiles'])
    assert list(_nr.molecule_id) == list(_ns.molecule_id) and _nr.molecule_id.is_unique
    assert _nr.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _nr.to_csv('submission.csv', index=False)
    print('N78_NEURAL_APPLIED', json.dumps(dict(_nst, device=_ndev, bundle=str(_nb), weight=N78_WEIGHT, offset=N78_OFFSET)), flush=True)
except Exception as _n78x:
    if _n78_strict:
        raise
    if _n78b is not None:
        open('submission.csv', 'wb').write(_n78b)
    print('N78_NEURAL_FAILED -> child-064b file kept:', repr(_n78x), flush=True)
'''
MSG = ("exp002 child-078 = child-064b r3 (public 0.465) + sanpier's fixed neural rerank of the final 25 (casmi-spectrum-model-v1, "
       "RRF weight 0.15, offset 3; the 0.466 public lever); D-2026-10-25-03")
src = lambda c: ''.join(c['source'])
mk = lambda s: dict(cell_type='code', metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb = json.loads(next(SRC_DIR.glob('*.ipynb')).read_text(encoding='utf-8'))
    cells = nb['cells']
    ins = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and src(c).startswith('# ---- child-063 (D-2026-10-22-03, = child-059')]
    assert len(ins) == 1
    cells.insert(ins[0] + 1, mk(CELL))
    for c in cells:
        if c['cell_type'] == 'code':
            compile('\n'.join(l for l in src(c).splitlines() if not l.lstrip().startswith(('!', '%'))), 'c', 'exec')
    meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
    slug = 'enveda-exp002-c078-c064b-nrr015'
    meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
    meta['dataset_sources'] = list(dict.fromkeys(list(meta['dataset_sources']) + [MODEL_DS]))
    out = ROOT / 'EXP/EXP002/kernels/c078_c064b_nrr015'
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    (out / 'message.txt').write_text(MSG, encoding='utf-8')
    print('built', out.relative_to(ROOT), meta['id'], '| cells', len(cells), '| datasets', meta['dataset_sources'][-2:])
    return out, CELL


RECIPES = {'a': (0.25, 1.0, None), 'b': (0.25, 1.0, 0.5),   # D-2026-10-26-04: (a) public 0.467, (b) romanrozen 0.468 consensus
           'c': (0.25, 3.0, 0.75)}                       # D-2026-10-28-08: alexchilton leader-safe w_mid 0.75 (public-tuned, post-hoc)
MSG_B = {'a': "exp002 child-078b-a = child-064b r3 (public 0.465) + sanpier's neural rerank, RRF weight 0.25 offset 1 (the public 0.467 recipe); D-2026-10-26-04 / expA177",
         'b': "exp002 child-078b-b = child-064b r3 (public 0.465) + sanpier's neural rerank, leader-safe consensus: rank 1 from RRF 0.25 offset 1, ranks 2-25 from RRF 0.50 offset 1 (romanrozen 0.468 recipe); D-2026-10-26-04 / expA177",
         'c': "exp002 child-078b-c = child-064b r3 (public 0.465) + sanpier's neural rerank, leader-safe: rank 1 from RRF 0.25 offset 3, ranks 2-25 from RRF 0.75 offset 3 (alexchilton 0.472 recipe; public-tuned, post-hoc); D-2026-10-28-08"}


def build_b(r):
    """child-078b: child-078's cell with a public recipe (rank 1 can change at offset 1); built for rhrh (D-2026-10-26-02)."""
    w, off, mid = RECIPES[r]
    cell = CELL.replace('N78_WEIGHT, N78_OFFSET = 0.15, 3.0', f'N78_WEIGHT, N78_OFFSET, N78_MID = {w}, {off}, {mid}')
    old = "                    _new = [_nc[i] for i in _n78_rrf(_comb.mean(0), N78_WEIGHT, N78_OFFSET)]\n"
    assert cell.count(old) == 1
    cell = cell.replace(old, "                    _sc = _comb.mean(0)\n"
                             "                    _ord = list(_n78_rrf(_sc, N78_WEIGHT, N78_OFFSET))\n"
                             "                    if N78_MID is not None:   # leader-safe consensus: keep the lead, re-order ranks 2-25 at N78_MID\n"
                             "                        _ord = [_ord[0]] + [i for i in _n78_rrf(_sc, N78_MID, N78_OFFSET) if i != _ord[0]]\n"
                             "                    _new = [_nc[i] for i in _ord]\n")
    cell = cell.replace('# ---- child-078 (D-2026-10-25-03)', f'# ---- child-078b-{r} (D-2026-10-26-04)')
    nb = json.loads(next(SRC_DIR.glob('*.ipynb')).read_text(encoding='utf-8'))
    cells = nb['cells']
    ins = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and src(c).startswith('# ---- child-063 (D-2026-10-22-03, = child-059')]
    assert len(ins) == 1
    cells.insert(ins[0] + 1, mk(cell))
    for c in cells:
        if c['cell_type'] == 'code':
            compile('\n'.join(l for l in src(c).splitlines() if not l.lstrip().startswith(('!', '%'))), 'c', 'exec')
    meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
    slug = f'enveda-exp002-c078b{r}-c064b-nrr'
    meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
    meta['dataset_sources'] = list(dict.fromkeys(list(meta['dataset_sources']) + [MODEL_DS]))
    out = ROOT / f'EXP/EXP002/kernels/c078b{r}_c064b_nrr'
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    (out / 'message.txt').write_text(MSG_B[r], encoding='utf-8')
    print('built', out.relative_to(ROOT), meta['id'])
    return out, cell


if __name__ == '__main__':
    import sys
    if sys.argv[1:2] == ['b']:
        for _r in RECIPES:
            build_b(_r)
    else:
        build()
