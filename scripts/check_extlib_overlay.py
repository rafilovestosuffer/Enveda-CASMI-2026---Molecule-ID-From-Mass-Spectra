"""Execute the real notebook overlay on synthetic nonzero matches; never submit.

The previous child-099 runtime check had zero fires. This verifies its actual
rank-1/rank-2 mutation and protection branches without touching real lists.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import tempfile

import numpy as np
import pandas as pd


def extract_overlay(notebook):
    nb = json.loads(Path(notebook).read_text(encoding='utf-8'))
    cells = [''.join(c.get('source', [])) for c in nb['cells'] if c['cell_type'] == 'code']
    candidates = [s for s in cells if 'def _apex_extlib_overlay(' in s]
    if len(candidates) != 1:
        raise ValueError('Expected one overlay definition')
    source = candidates[0]
    functions = [n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef)
                 and n.name == '_apex_extlib_overlay']
    namespace = {}
    exec(compile(ast.Module(body=functions, type_ignores=[]), 'actual_notebook_overlay', 'exec'), namespace)
    return namespace['_apex_extlib_overlay'], hashlib.sha256(source.encode()).hexdigest()


def check(notebook, expect_band):
    overlay, sha = extract_overlay(notebook)
    with tempfile.TemporaryDirectory(prefix='enveda-overlay-synthetic-') as td:
        root = Path(td)
        work, inp = root / 'working', root / 'input'
        work.mkdir()
        library = inp / 'synthetic_extlib'
        library.mkdir(parents=True)
        cases = [('strong', 1.), ('band_new', .75), ('band_present', .75),
                 ('band_top1', .75), ('band_top2', .75), ('protected', 1.),
                 ('below_band', .65), ('three_peaks', 1.), ('wrong_mode', 1.),
                 ('mass_miss', 1.)]
        rows, refs, mzs, intensities, submissions = [], [], [], [], []
        default = ['C' * i for i in range(1, 26)]
        originals = {}
        for i, (name, similarity) in enumerate(cases):
            mid = 'synthetic_' + name
            precursor = float(200 + i * 100)
            qm = [40., 60., 80., 100.]
            rm = [20., 40., 60., 80., 100.]
            ri = [4. / similarity ** 2 - 4., 1., 1., 1., 1.]
            if name == 'three_peaks':
                qm = qm[:3]
            rows.append({'molecule_id': mid, 'precursor_mz': precursor,
                         'ionization_mode': 'positive', 'adduct': '[M+H]+',
                         'ms2_mzs': qm, 'ms2_normalized_intensities': [1.] * len(qm)})
            refs.append({'normalized_smiles': 'CCN', 'precursor_mz': precursor + (1. if name == 'mass_miss' else 0.),
                         'ionization_mode': 'negative' if name == 'wrong_mode' else 'positive', 'inchikey14': ''})
            mzs.append(rm)
            intensities.append(ri)
            candidate_list = list(default)
            if name == 'band_present':
                candidate_list[8] = 'CCN'
            elif name == 'band_top1':
                candidate_list[0] = 'CCN'
            elif name == 'band_top2':
                candidate_list[1] = 'CCN'
            originals[mid] = candidate_list
            submissions.append({'molecule_id': mid, 'smiles': ';'.join(candidate_list)})
        pd.DataFrame(rows).to_parquet(inp / 'test.parquet', index=False)
        pd.DataFrame(refs).to_parquet(library / 'ext_meta.parquet', index=False)
        # Published A has a per-structure mono_mass table. It is not row-aligned
        # to the spectrum table and the overlay intentionally does not use it.
        pd.DataFrame({'mono_mass': [45.]}).to_parquet(library / 'ext_mass.parquet', index=False)
        np.save(library / 'ext_mz.npy', np.array(mzs))
        np.save(library / 'ext_in.npy', np.array(intensities))
        pd.DataFrame(submissions).to_csv(work / 'submission.csv', index=False)
        pd.DataFrame({'molecule_id': list(originals),
                      'library_max': [.9 if m == 'synthetic_protected' else .2 for m in originals]}
                     ).to_parquet(work / 'frozen_candidate_evidence.parquet', index=False)
        overlay(str(work), str(inp))
        result = pd.read_csv(work / 'submission.csv').set_index('molecule_id').smiles.str.split(';').to_dict()
        audit = json.loads((work / 'apex_extlib_audit.json').read_text())
        assert result['synthetic_strong'] == (['CCN'] + default)[:25]
        for name in ['protected', 'below_band', 'three_peaks', 'wrong_mode', 'mass_miss', 'band_top1', 'band_top2']:
            assert result['synthetic_' + name] == originals['synthetic_' + name], name
        for name in ['band_new', 'band_present']:
            mid = 'synthetic_' + name
            if expect_band:
                old = [s for s in originals[mid] if s != 'CCN']
                assert result[mid] == (old[:1] + ['CCN'] + old[1:])[:25], name
                assert result[mid][0] == originals[mid][0]
            else:
                assert result[mid] == originals[mid], name
        assert all(len(x) == 25 and len(set(x)) == 25 for x in result.values())
        assert audit['hits'] == 1 and audit['promoted'] == 1
        if expect_band:
            assert audit['band'] == 4 and audit['band_moved'] == 2
        return {'pass': True, 'synthetic_cases': len(cases), 'overlay_sha256': sha,
                'notebook_sha256': hashlib.sha256(Path(notebook).read_bytes()).hexdigest(),
                'audit': audit, 'band_expected': expect_band,
                'scope': 'Exact notebook function; synthetic runtime correctness only, not empirical MRR.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--notebook', type=Path, required=True)
    parser.add_argument('--band', action='store_true')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = check(args.notebook, args.band)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
