"""child-115 = child-112 (goodpjw2008 0.505 notebook + SPEC_W 0) + ICESWAP, one cell appended after E180X (23 Nov 2026).

ICESWAP (D-2026-11-23-05, fixed before any child-115 number): in the final list, ranks 1 and 2 are swapped iff
  (a) both structures have a finite ICEBERG score in the pipeline's own evidence table (neural_candidate_features.parquet,
      column 'ice' = the frozen pipeline's ICE_SCORES, matched by the exact SMILES string),
  (b) both have the same molecular formula,
  (c) ICE(rank 2) > ICE(rank 1),
  (d) the molecule's library_max < 0.87 (library-supported leaders are never moved, as in the public PARALLAX stage),
  (e) the rank-2 structure is not rank 1 of another test molecule (keeps the UNIQ 1.1 invariant).
Everything else is unchanged. Any error, a missing evidence table or the session-time guard keeps the file as it is.

Evidence (laptop, D-2026-11-23-05): the expA218 replay of child-106 (226 MassBank molecules absent from train, own
references removed from every library; child-106 is the base of child-112's lineage). Because MassSpecGym is 99.7 %
inside train, these molecules are essentially outside ICEBERG's msg_all training set. Rule (a)-(d): fires on 34 of 213
lists, truth moves rank 2 -> 1 for 11 and rank 1 -> 2 for 5, net +6 (panel MRR +0.014). ICE alone separates rank-2
truths from rank-1 truths (gap rank2 - rank1: median +0.01 vs mean -0.145); GLACIER does not (net -1).

The commit run (fast mode) runs only the cell's synthetic self-test and does not touch submission.csv; the scoring rerun
applies the rule after every other stage.

    python EXP/EXP002/kernels/build_c115_iceswap.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = ROOT / 'EXP/EXP002/kernels/enveda-exp002-c112-npx-specw0'
SRC_NB = SRC_DIR / 'enveda-exp002-c112-npx-specw0.ipynb'
SRC_SHA = '6bb12d298ec9584a6c6ba915343ce93581f00534ce779bd007c63ce9e5668f4f'
SLUG = 'enveda-exp002-c115-iceswap'
PUSH_MAX = 1_040_000   # Kaggle refuses notebooks above ~1 MiB (23 Nov: 1,086,706 refused, 1,035,217 accepted)
MSG = ('exp002 child-115 = child-112 (goodpjw2008 0.505 notebook + SPEC_W 0) + ICESWAP: ranks 1-2 swapped when both have '
       'finite ICEBERG scores, the same formula, ICE(2) > ICE(1), library_max < 0.87 and rank 2 is not another '
       "molecule's rank 1 (D-2026-11-23-05; expA218 replay net +6 of 213).")

CELL = r'''# ===== child-115: ICESWAP - ICEBERG decides ranks 1-2 among same-formula isomers (D-2026-11-23-05) =====
# Runs after every other stage (E180X is the cell above). In the final list, ranks 1 and 2 are swapped iff
#   (a) both structures have a finite ICEBERG score in the pipeline's evidence table (neural_candidate_features.parquet,
#       column 'ice', matched by the exact SMILES string), (b) both have the same molecular formula,
#   (c) ICE(rank 2) > ICE(rank 1), (d) the molecule's library_max < 0.87, (e) the rank-2 structure is not rank 1 of
#       another test molecule (UNIQ invariant).
# Evidence: expA218 replay (226 MassBank molecules absent from train, own references removed): 34 of 213 lists fire,
# 11 truths move rank 2 -> 1 and 5 move rank 1 -> 2 (net +6). Fail-safe: any error keeps submission.csv as it is.
import math as _is_math, json as _is_json, time as _is_time
from collections import Counter as _is_Counter
from pathlib import Path as _is_Path

_IS_LIB_MAX = 0.87


def is_formula(s):
    from rdkit import Chem
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    m = Chem.MolFromSmiles(str(s))
    return CalcMolFormula(m) if m is not None else None


def is_decide(lst, ice, lib_max, first, formula=is_formula):
    """lst: candidate SMILES; ice: dict SMILES -> float; first: Counter of rank-1 SMILES over all molecules."""
    if len(lst) < 2:
        return lst, 'short'
    a, b = lst[0], lst[1]
    ia, ib = ice.get(a), ice.get(b)
    if ia is None or ib is None or not (_is_math.isfinite(ia) and _is_math.isfinite(ib)):
        return lst, 'ice_missing'
    if not (lib_max < _IS_LIB_MAX):
        return lst, 'library_protected'
    fa = formula(a)
    if fa is None or fa != formula(b):
        return lst, 'formula_differs'
    if not ib > ia:
        return lst, 'leader_ice_higher'
    if first.get(b, 0) > 0:
        return lst, 'uniq_guard'
    return [b, a] + list(lst[2:]), 'swapped'


def is_run(root, max_s=600):
    import pandas as pd
    root = _is_Path(root)
    t0 = _is_time.monotonic()
    path = root / 'submission.csv'
    src = pd.read_csv(path, dtype=str, keep_default_na=False)
    evp = root / 'neural_candidate_features.parquet'
    if not evp.is_file():
        evp = root / 'frozen_candidate_evidence.parquet'
    ev = pd.read_parquet(evp, columns=['molecule_id', 'smiles', 'ice', 'library_max'])
    ev['molecule_id'] = ev.molecule_id.astype(str)
    ev['ice'] = pd.to_numeric(ev.ice, errors='coerce')
    ev['library_max'] = pd.to_numeric(ev.library_max, errors='coerce').fillna(0.0)
    ICE = {m: dict(zip(g.smiles.astype(str), g.ice.astype(float))) for m, g in ev.groupby('molecule_id', sort=False)}
    LIB = ev.groupby('molecule_id').library_max.max().to_dict()
    lists = [s.split(';') for s in src.smiles]
    first = _is_Counter(l[0] for l in lists)
    out, reasons = [], []
    for mid, lst in zip(src.molecule_id.astype(str), lists):
        if _is_time.monotonic() - t0 > max_s:
            out.append(lst); reasons.append('time_budget'); continue
        if mid not in ICE:
            out.append(lst); reasons.append('no_evidence'); continue
        try:
            new, why = is_decide(lst, ICE[mid], float(LIB.get(mid, 0.0)), first)
        except Exception as exc:
            new, why = lst, 'error:' + type(exc).__name__
        if why == 'swapped':
            first[lst[0]] -= 1
            first[new[0]] += 1
        out.append(new); reasons.append(why)
    dest = pd.DataFrame({'molecule_id': src.molecule_id, 'smiles': [';'.join(l) for l in out]})
    assert dest.molecule_id.tolist() == src.molecule_id.tolist()
    for a, b in zip(src.smiles, dest.smiles):
        x, y = a.split(';'), b.split(';')
        assert sorted(x) == sorted(y) and 1 <= len(y) <= 25 and len(set(y)) == len(y)
        assert x[2:] == y[2:]
    src.to_csv(root / 'submission_pre_iceswap.csv', index=False)
    tmp = root / 'submission.iceswap.tmp'
    dest.to_csv(tmp, index=False)
    assert pd.read_csv(tmp, dtype=str, keep_default_na=False).equals(dest)
    tmp.replace(path)
    cnt = _is_Counter(reasons)
    pd.DataFrame({'molecule_id': src.molecule_id, 'reason': reasons}).to_csv(root / 'iceswap_audit.csv', index=False)
    rep = dict(rows=len(dest), swapped=cnt.get('swapped', 0), reasons=dict(cnt), evidence=evp.name,
               ice_finite_rows=int(ev.ice.notna().sum()), elapsed_s=round(_is_time.monotonic() - t0, 1))
    (root / 'iceswap_report.json').write_text(_is_json.dumps(rep, indent=2))
    return rep


def is_selftest():
    first = _is_Counter(['X1', 'CCO', 'Y'])
    ice = {'CCO': 0.30, 'COC': 0.40, 'CCC': 0.50, 'OCC': 0.10}
    assert is_decide(['CCO', 'COC', 'Z'], ice, 0.10, _is_Counter(['CCO'])) == (['COC', 'CCO', 'Z'], 'swapped')
    assert is_decide(['COC', 'CCO'], ice, 0.10, _is_Counter())[1] == 'leader_ice_higher'
    assert is_decide(['CCO', 'CCC'], ice, 0.10, _is_Counter())[1] == 'formula_differs'
    assert is_decide(['CCO', 'COC'], ice, 0.87, _is_Counter())[1] == 'library_protected'
    assert is_decide(['CCO', 'NOPE'], ice, 0.10, _is_Counter())[1] == 'ice_missing'
    assert is_decide(['CCO', 'COC'], dict(ice, COC=float('nan')), 0.10, _is_Counter())[1] == 'ice_missing'
    assert is_decide(['CCO', 'COC'], ice, 0.10, _is_Counter(['COC']))[1] == 'uniq_guard'
    assert is_decide(['CCO'], ice, 0.10, first)[1] == 'short'
    import tempfile, pandas as pd
    with tempfile.TemporaryDirectory() as d:
        d = _is_Path(d)
        pd.DataFrame({'molecule_id': ['m1', 'm2', 'm3'], 'smiles': ['CCO;COC;C', 'CCC;OCC', 'COC;CCO']}).to_csv(d / 'submission.csv', index=False)
        pd.DataFrame({'molecule_id': ['m1', 'm1', 'm2', 'm2', 'm3', 'm3'], 'smiles': ['CCO', 'COC', 'CCC', 'OCC', 'COC', 'CCO'],
                      'ice': [0.3, 0.4, 0.5, 0.6, 0.2, 0.9], 'library_max': [0.1, 0.1, 0.1, 0.1, 0.95, 0.95]}).to_parquet(d / 'neural_candidate_features.parquet')
        rep = is_run(d)
        got = pd.read_csv(d / 'submission.csv', dtype=str, keep_default_na=False).smiles.tolist()
        # m1: COC is rank 1 of m3 -> uniq_guard; m2: formulas differ; m3: library protected
        assert got == ['CCO;COC;C', 'CCC;OCC', 'COC;CCO'], got
        assert rep['reasons'] == {'uniq_guard': 1, 'formula_differs': 1, 'library_protected': 1}, rep
        pd.DataFrame({'molecule_id': ['m1', 'm2'], 'smiles': ['CCO;COC;C', 'CCC;OCC']}).to_csv(d / 'submission.csv', index=False)
        rep = is_run(d)
        got = pd.read_csv(d / 'submission.csv', dtype=str, keep_default_na=False).smiles.tolist()
        assert got == ['COC;CCO;C', 'CCC;OCC'] and rep['swapped'] == 1, (got, rep)
    return True


if "ROOT" in globals():
    _is_left = 8.8 * 3600 - (_is_time.time() - float(globals().get("NB_T0", _is_time.time())))
    if bool(globals().get("PIPELINE_DONE")):
        if _is_left < 180:
            print("[iceswap] skipped: session time guard, %.0f s left" % _is_left, flush=True)
        else:
            try:
                print("[iceswap]", _is_json.dumps(is_run(ROOT, max_s=min(600, _is_left - 120))), flush=True)
            except Exception as _is_exc:
                print("[iceswap] FAILED, submission.csv kept as it was:", repr(_is_exc)[:400], flush=True)
    else:
        try:
            is_selftest()
            print("[iceswap] commit self-test ok (submission.csv not touched) ICESWAP_SELFTEST_OK", flush=True)
        except Exception as _is_exc:
            print("[iceswap] commit self-test FAILED:", repr(_is_exc)[:400], flush=True)
'''


def main():
    raw = SRC_NB.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SRC_SHA, 'child-112 notebook changed'
    nb = json.loads(raw.decode('utf-8'))
    codes = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code']
    last = ''.join(nb['cells'][codes[-1]]['source'])
    assert 'E180X 1.1' in last and 'ex_run(str(ROOT)' in last, 'last code cell is not E180X'
    cfg = ''.join(nb['cells'][codes[0]]['source']) + ''.join(nb['cells'][codes[1]]['source'])
    assert "COMMIT_MODE = 'fast'" in ''.join(''.join(nb['cells'][i]['source']) for i in codes), 'commit mode is not fast'
    compile(CELL, 'iceswap_cell', 'exec')
    ns = {}
    exec(compile(CELL, 'iceswap_cell', 'exec'), ns)   # ROOT not defined here -> only the definitions run
    assert ns['is_selftest']() is True
    cell = {'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [],
            'source': CELL.splitlines(keepends=True)}
    nb['cells'].append(cell)
    dropped = []
    def size(n):
        return len(json.dumps(n, indent=1, ensure_ascii=False).encode('utf-8'))
    while size(nb) > PUSH_MAX:
        idx = max(i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'markdown')
        dropped.append((idx, len(''.join(nb['cells'][idx]['source']))))
        del nb['cells'][idx]
    meta0 = json.loads((SRC_DIR / 'kernel-metadata.json').read_text(encoding='utf-8'))
    assert meta0['enable_gpu'] and not meta0['enable_internet'] and meta0['machine_shape'] == 'NvidiaTeslaT4'
    out = ROOT / f'EXP/EXP002/kernels/{SLUG}'
    out.mkdir(parents=True, exist_ok=True)
    meta = dict(meta0, id=f'rafiurrahman01/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    body = json.dumps(nb, indent=1, ensure_ascii=False).encode('utf-8')
    (out / f'{SLUG}.ipynb').write_bytes(body)
    (out / 'message.txt').write_text(MSG + '\n', encoding='utf-8')
    print('written', out, len(body), 'bytes; dropped markdown cells', dropped,
          'sha256', hashlib.sha256(body).hexdigest())


if __name__ == '__main__':
    main()
