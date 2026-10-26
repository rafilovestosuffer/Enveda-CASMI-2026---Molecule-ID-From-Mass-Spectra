"""child-081 (D-2026-10-26-08, built only if expA178 passes): child-064b r3 + MetFrag-lite same-formula isomer re-rank of
the FINAL list for every molecule.

The lineage already imports the v7c MetFrag-lite scorer (`frag_rescore`, cell 52) but uses it only for molecules without
forward-model scores. child-081 adds one cell after child-064b's class-3 insert: for each molecule, the 25 final candidates
are scored by frag_rescore.score_molecule on the molecule's spectra (intensities scaled to base peak 1, <= 16 spectra, as
`EXP/EXP002/mfl/eval_mfl.py`), and inside each same-formula group the group's slots are re-ordered by
z(-log rank) + C81_A z(MFL) (groups with < 2 finite scores untouched). Exactly the integration expA178 measured.
    .venv/Scripts/python.exe EXP/EXP002/children/child-081/build.py <a>
Output: EXP/EXP002/kernels/c081_c064b_mfl_a<a>/ (Rafi metadata; retarget with children/to_rhrh.py).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/c064b_r3'
A = float(sys.argv[1])
CELL = '''# ---- child-081 (D-2026-10-26-08): MetFrag-lite same-formula isomer re-rank of the final list, every molecule. After child-063.
C81_A = __A__
_c81_strict = not bool(globals().get('IS_RERUN', True))
_c81b = None
try:
    import frag_rescore as _c81fr
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula as _c81cf
    _c81b = open('submission.csv', 'rb').read()
    _c81s = pd.read_csv('submission.csv', dtype=str, keep_default_na=False)
    _c81by = {str(m): g for m, g in te.groupby('molecule_id', sort=False)}
    _c81fc, _c81frm, _c81st, _c81t0 = {}, {}, dict(molecules=0, scored=0, groups=0, changed=0, changed_top1=0, failed=0), time.time()

    def _c81z(v):
        ok = np.isfinite(v); out = np.zeros(len(v))
        if ok.sum() >= 2 and v[ok].std() > 0:
            out[ok] = (v[ok] - v[ok].mean()) / v[ok].std()
        return out

    def _c81form(s):
        if s not in _c81frm:
            _m = Chem.MolFromSmiles(s)
            _c81frm[s] = _c81cf(_m) if _m is not None else None
        return _c81frm[s]

    _c81rows = []
    for _cm, _cv in zip(_c81s.molecule_id, _c81s.smiles):
        _ct = _cv.split(';'); _c81st['molecules'] += 1
        _g = _c81by.get(str(_cm))
        if _g is not None and len(_ct) >= 2:
            try:
                _sp = []
                for _r in _g.itertuples():
                    _mz = np.asarray(_r.ms2_mzs, np.float64); _it = np.asarray(_r.ms2_normalized_intensities, np.float64)
                    if len(_mz) and np.isfinite(_it).any() and _it.max() > 0:
                        _sp.append(dict(mz=_mz, it=_it / _it.max(), adduct=_r.adduct, prec=float(_r.precursor_mz),
                                        mode=1 if str(_r.ionization_mode).lower().startswith('pos') else -1))
                _sp = _sp[:16]
                if _sp:
                    _sc = _c81fr.score_molecule(_sp, _ct, cache=_c81fc)
                    _mf = np.asarray([np.nan if v is None else float(v) for v in _sc], float)
                    _c81st['scored'] += 1
                    _base = -np.log(np.arange(1, len(_ct) + 1)); _ord = np.arange(len(_ct)); _grp = {}
                    for _i, _x in enumerate(_ct):
                        _grp.setdefault(_c81form(_x), []).append(_i)
                    for _f, _idx in _grp.items():
                        _idx = np.asarray(_idx)
                        if _f is None or len(_idx) < 2 or np.isfinite(_mf[_idx]).sum() < 2:
                            continue
                        _c81st['groups'] += 1
                        _s = _c81z(_base[_idx]) + C81_A * _c81z(_mf[_idx])
                        _ord[_idx] = _idx[np.argsort(-_s, kind='stable')]
                    _new = [_ct[_i] for _i in _ord]
                    assert sorted(_new) == sorted(_ct)
                    _c81st['changed'] += int(_new != _ct); _c81st['changed_top1'] += int(_new[0] != _ct[0])
                    _ct = _new
            except Exception as _ex:
                _c81st['failed'] += 1
        _c81rows.append((_cm, ';'.join(_ct)))
    _c81r = pd.DataFrame(_c81rows, columns=['molecule_id', 'smiles'])
    assert list(_c81r.molecule_id) == list(_c81s.molecule_id) and _c81r.molecule_id.is_unique
    assert _c81r.smiles.map(lambda v: 1 <= len(v.split(';')) <= 25 and all(t.strip() for t in v.split(';'))).all()
    _c81r.to_csv('submission.csv', index=False)
    print('C81_MFL_APPLIED', json.dumps(dict(_c81st, a=C81_A, seconds=round(time.time() - _c81t0))), flush=True)
except Exception as _c81x:
    if _c81_strict:
        raise
    if _c81b is not None:
        open('submission.csv', 'wb').write(_c81b)
    print('C81_MFL_FAILED -> child-064b file kept:', repr(_c81x), flush=True)
'''
src = lambda c: ''.join(c['source'])
mk = lambda s: dict(cell_type='code', metadata={}, outputs=[], execution_count=None, source=s.splitlines(keepends=True))


def build():
    nb = json.loads(next(SRC_DIR.glob('*.ipynb')).read_text(encoding='utf-8'))
    cells = nb['cells']
    ins = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and src(c).startswith('# ---- child-063 (D-2026-10-22-03, = child-059')]
    fr = [i for i, c in enumerate(cells) if c['cell_type'] == 'code' and 'import frag_rescore' in src(c)]
    assert len(ins) == 1 and len(fr) == 1 and fr[0] < ins[0]
    cells.insert(ins[0] + 1, mk(CELL.replace('__A__', repr(A))))
    s_all = '\n'.join(src(c) for c in cells if c['cell_type'] == 'code')
    assert 'from rdkit import Chem' in s_all or 'import rdkit.Chem as Chem' in s_all
    for c in cells:
        if c['cell_type'] == 'code':
            compile('\n'.join(l for l in src(c).splitlines() if not l.lstrip().startswith(('!', '%'))), 'c', 'exec')
    meta = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
    tag = f'{A:g}'.replace('.', 'p')
    slug = f'enveda-exp002-c081-c064b-mfl-a{tag}'
    meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb')
    out = ROOT / f'EXP/EXP002/kernels/c081_c064b_mfl_a{tag}'
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    (out / 'message.txt').write_text(f"exp002 child-081 = child-064b r3 (public 0.465) + MetFrag-lite same-formula isomer re-rank of the final list for every molecule, a {A:g} (expA178 pass); D-2026-10-26-08", encoding='utf-8')
    print('built', out.relative_to(ROOT), meta['id'])


if __name__ == '__main__':
    build()
