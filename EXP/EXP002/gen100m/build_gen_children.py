"""Generated natural-product candidates on top of child-106 (expA224; built only after expA223's read rule says GO).

The gen cell is appended after child-106's last cell (every child-106 cell stays byte-identical) and rewrites the final
submission.csv, like the rank-map probes (EXP/EXP002/children/probes/build_rankmap_c106.py). Candidates come from the
Tay et al. 2023 RNN samples (CC0; index built by expA223, attached as the kernel output
rafiurrahman01/enveda-exp223-gen100m-index -> gen_index.parquet with canon, formula, mass, taut, n = sampling count).
For each molecule the formula is that of child-106's rank-1 candidate (178 of 185 retained truths below rank 1 share the
head's formula); generated structures with that formula whose tautomer hash is not already among child-106's 25 are
ranked by sampling count.

  g1  probe, NOT a final pick: the list is the top-25 new generated structures only (CCO when none) -> the public score is
      the incremental reservoir that frequency alone can reach (truths child-106 does not have anywhere in its 25).
  g1t probe, NOT a final pick: the single top new generated structure alone -> score x N = molecules whose truth it is
      (with R2 from D-2026-11-21-01 this predicts the net effect of a rank-1 or rank-2 insertion before it is submitted).
  g2  child: the base with the top new generated structure inserted at rank K (ranks K-24 shift down one; rank 25
      drops). K comes from the expA224 rule (reports/expA224_prereg_2026-11-21.md): smallest K in {2, 3, 5, 10} with
      g / K > loss_K.

    python EXP/EXP002/gen100m/build_gen_children.py g1|g1t
    python EXP/EXP002/gen100m/build_gen_children.py g2 --k K [--base c106|c109]
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BASES = {  # base notebook dir, sha256 of its notebook, number of code cells
    'c106': (ROOT / 'EXP/EXP002/kernels/c106_taeyang_0495',
             '82a14431a2b4c59d9fe0f3d1423519747f9a77d8f8e2d5eb010aab7a6610152a'),
    'c109': (ROOT / 'EXP/EXP002/kernels/enveda-exp002-c109-aprior-uniq',
             'd368b1829f339d6d371698fa8057a9758ddd619401483f26e5802c67d7d004d8'),
}
GEN_KERNEL = 'rafiurrahman01/enveda-exp223-gen100m-index'

CELL = r'''# ---- GEN __TAG__ (expA224): generated NP candidates (Tay et al. 2023 RNN samples, CC0; index from expA223) ----
# g1 = probe (top-25 new generated structures only); g1t = top-1 only; g2 = base with the top new structure at rank __K__.
import csv as _g_csv, glob as _g_glob, json as _g_json, os as _g_os, time as _g_time
from pathlib import Path as _G_Path
_g_t0 = _g_time.time()
_G_V = '__V__'
_G_K = __K__
_g_root = _G_Path(globals().get('ROOT', '/kaggle/working'))
_g_sub = _g_root / 'submission.csv'
with open(_g_sub, newline='', encoding='utf-8') as _g_f:
    _g_rows = list(_g_csv.DictReader(_g_f))
assert _g_rows and all(list(_r) == ['molecule_id', 'smiles'] for _r in _g_rows), 'gen: columns'
import rdkit as _g_rdkit
from rdkit import Chem as _g_Chem, RDLogger as _g_RDLogger
from rdkit.Chem import rdMolDescriptors as _g_rdMD, rdMolHash as _g_rdMH
from rdkit.Chem.MolStandardize import rdMolStandardize as _g_rdMS
_g_RDLogger.DisableLog('rdApp.*')
_g_TE = _g_rdMS.TautomerEnumerator()
# identity = the scorer's key (metric/casmi-mean-reciprocal-rank v13: stereo stripped, RDKit 2026.03.3 tautomer-canonical
# InChIKey14) when the pinned RDKit is loaded; otherwise the HetAtomTautomer hash (coarser: can only exclude more)
_G_EXACT = _g_rdkit.__version__ == '2026.03.3'


def _g_ident(_m):
    try:
        if _G_EXACT:
            return _g_Chem.MolToInchiKey(_g_TE.Canonicalize(_m))[:14] or None
        return _g_rdMH.MolHash(_g_Chem.Mol(_m), _g_rdMH.HashFunction.HetAtomTautomer)
    except Exception:
        return None


def _g_key(_s):
    try:
        _m = _g_Chem.MolFromSmiles(_s) if _s else None
    except Exception:
        _m = None
    if _m is None:
        return None, None
    _g_Chem.RemoveStereochemistry(_m)
    return _g_rdMD.CalcMolFormula(_m), _g_ident(_m)


_g_lists, _g_form, _g_have = [], [], []
for _r in _g_rows:
    _t = [_x.strip() for _x in (_r['smiles'] or '').split(';') if _x.strip()]
    _keys = [_g_key(_x) for _x in _t]
    _g_lists.append(_t)
    _g_form.append(next((_f for _f, _h in _keys if _f), None))
    _g_have.append({_h for _f, _h in _keys if _h})
_g_need = sorted({_f for _f in _g_form if _f})
_g_idx = sorted(_g_glob.glob('/kaggle/input/**/gen_index.parquet', recursive=True))
assert _g_idx, 'gen: gen_index.parquet not attached'
import pyarrow.dataset as _g_ds
_g_tbl = _g_ds.dataset(_g_idx[0], format='parquet').to_table(
    columns=['canon', 'formula', 'taut', 'n'], filter=_g_ds.field('formula').isin(_g_need)).to_pandas()
_g_tbl = _g_tbl.sort_values(['formula', 'n'], ascending=[True, False], kind='stable')
_g_by = {_f: _d for _f, _d in _g_tbl.groupby('formula', sort=False)}
_g_out, _g_stats = [], dict(molecules=len(_g_rows), with_formula=sum(_f is not None for _f in _g_form),
                            with_gen=0, gen_rows=int(len(_g_tbl)), inserted=0)
for _r, _t, _f, _have in zip(_g_rows, _g_lists, _g_form, _g_have):
    _d = _g_by.get(_f)
    _new = []
    if _d is not None:
        for _c in _d['canon'].tolist()[:200]:
            _h = _g_key(_c)[1]
            if _h is not None and _h not in _have:
                _new.append(_c)
                _have.add(_h)
                if len(_new) >= 25:
                    break
    _g_stats['with_gen'] += int(bool(_new))
    if _G_V == 'g1':
        _n = _new[:25] if _new else ['CCO']
    elif _G_V == 'g1t':
        _n = _new[:1] if _new else ['CCO']
    else:
        _n = (_t[:_G_K - 1] + _new[:1] + _t[_G_K - 1:24]) if (_new and len(_t) >= _G_K - 1) else (_t or ['CCO'])
        _g_stats['inserted'] += int(bool(_new and len(_t) >= _G_K - 1))
    _g_out.append((_r['molecule_id'], ';'.join(_n[:25])))
assert [_m for _m, _ in _g_out] == [_r['molecule_id'] for _r in _g_rows], 'gen: molecule order'
assert all(1 <= len(_s.split(';')) <= 25 for _, _s in _g_out), 'gen: list length'
_g_tmp = str(_g_sub) + '.gen'
with open(_g_tmp, 'w', newline='', encoding='utf-8') as _g_f:
    _g_w = _g_csv.writer(_g_f, lineterminator='\n')
    _g_w.writerow(['molecule_id', 'smiles'])
    _g_w.writerows(_g_out)
_g_os.replace(_g_tmp, _g_sub)
_g_stats.update(variant=_G_V, k=_G_K, seconds=round(_g_time.time() - _g_t0, 1), pipeline_done=bool(globals().get('PIPELINE_DONE')),
                is_rerun=bool(globals().get('IS_RERUN')), index=_g_idx[0], exact_key=_G_EXACT, rdkit=_g_rdkit.__version__)
(_g_root / 'gen_audit.json').write_text(_g_json.dumps(_g_stats), encoding='utf-8')
print('GEN___TAG___APPLIED', _g_json.dumps(_g_stats), flush=True)
'''

MSG = {
    'g1': 'exp002 PROBE G1 child-106: top-25 NEW generated NP structures only (Tay 2023 RNN samples, sampling-count order, '
          'formula of child-106 rank 1, child-106 candidates excluded) = incremental generated reservoir (expA224). Not a final pick.',
    'g1t': 'exp002 PROBE G1T child-106: the single top NEW generated NP structure (Tay 2023 RNN samples, sampling-count '
           'order, formula of child-106 rank 1) alone; xN = molecules whose truth it is (expA224). Not a final pick.',
    'g2': 'exp002 child-1XX = __BASE__ + top new generated NP structure (Tay 2023 RNN samples, sampling count, formula of '
          'rank 1) inserted at rank __K__ (expA224 rule).',
}


def build(v, k=2, base='c106'):
    assert v in MSG and base in BASES and k in (2, 3, 5, 10)
    assert v == 'g2' or base == 'c106', 'probes g1 / g1t are defined on child-106 (expA224 prereg)'
    src_dir, sha = BASES[base]
    src_nb = next(src_dir.glob('*.ipynb'))
    assert hashlib.sha256(src_nb.read_bytes()).hexdigest() == sha, f'{base} notebook changed'
    nb = json.loads(src_nb.read_text(encoding='utf-8'))
    n_parent = len(nb['cells'])
    cell = CELL.replace('__TAG__', v.upper()).replace('__V__', v).replace('__K__', str(k))
    compile(cell, 'gen', 'exec')
    nb['cells'].append(dict(cell_type='code', metadata={}, outputs=[], execution_count=None,
                            source=cell.splitlines(keepends=True)))
    slug = {'g1': 'enveda-exp002-probe-g1-c106', 'g1t': 'enveda-exp002-probe-g1t-c106',
            'g2': f'enveda-exp002-{base}-gen-rank{k}'}[v]
    out = ROOT / f'EXP/EXP002/kernels/{slug}'
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{slug}.ipynb').write_text(json.dumps(nb, indent=1, ensure_ascii=False) + chr(10), encoding='utf-8')
    back = json.loads((out / f'{slug}.ipynb').read_text(encoding='utf-8'))
    parent = json.loads(src_nb.read_text(encoding='utf-8'))
    assert len(back['cells']) == n_parent + 1
    assert all(''.join(a['source']) == ''.join(b['source']) for a, b in zip(parent['cells'], back['cells'][:n_parent]))
    meta = json.loads((src_dir / 'kernel-metadata.json').read_text(encoding='utf-8'))
    meta.update(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=f'{slug}.ipynb', is_private=True)
    meta['kernel_sources'] = sorted(set(meta.get('kernel_sources') or []) | {GEN_KERNEL})
    assert meta['enable_gpu'] and not meta['enable_internet']
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
    (out / 'message.txt').write_text(MSG[v].replace('__BASE__', {'c106': 'child-106', 'c109': 'child-109'}[base])
                                     .replace('__K__', str(k)), encoding='utf-8')
    print('built', out.relative_to(ROOT), 'cells', len(back['cells']))
    return cell


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('variant', choices=sorted(MSG))
    ap.add_argument('--k', type=int, default=2)
    ap.add_argument('--base', default='c106', choices=sorted(BASES))
    a = ap.parse_args()
    build(a.variant, a.k, a.base)
