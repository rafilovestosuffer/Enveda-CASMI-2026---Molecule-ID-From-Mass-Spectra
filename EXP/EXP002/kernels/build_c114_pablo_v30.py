"""child-114 = public pablodiegoo/enveda-casmi26-starter-notebook (v30, public 0.506), attributed fork, 23 Nov 2026.

Source: `kaggle kernels pull pablodiegoo/enveda-casmi26-starter-notebook -m` (official CLI) at 16:36 UTC 23 Nov, copied
unchanged to EXP/EXP002/kernels/src_pablodiegoo_0506_1123/. The competition Code tab (sorted by score, read 16:30 UTC)
shows this notebook at 0.506; the official leaderboard (16:23 UTC) shows team "Pablo Diego Pereira" (pablodiegoo) best
0.506 (16 submissions). It is an independent rewrite of the 0.495-0.505 public stack (not goodpjw2008's notebook):
Dual-Neural v1 + v80 (alexchilton/casmi26-scorer-train-v80), Omni-Adduct N-1c (all ten adducts, same-adduct edges),
N-1c D-L1 (train.parquet consensus anchors + edit-mass plausibility + 2-step), dual-mode neutral-mass sync (ranks 2-25),
ExtLib overlay with a tier-2 rank-2 hedge (cosine 0.72-0.80), P5 tail -> FR 3-25, APRIOR, UNIQ 1.1, NPX, E180X.
Its own ablation gates keep nakhun/casmi26-extlib2 and the cross-adduct overlay OFF (ENABLE_EXTLIB2 = False,
EXTLIB_CROSS_ADDUCT = False), so the extlib2 dataset is attached but not read for answers.

Why a second lineage: about 281 teams share public 0.505 with goodpjw2008 / kozykappa's notebook, and private ties go to
the earlier submission, so a byte-equal fork submitted later can never rank above that block. This fork is a different
code path with an equal-or-better public reading, i.e. an independent private draw (D-2026-11-23-03).

One edit, run mode only: COMMIT_MODE 'smoke' -> 'fast' (the commit run copies sample_submission.csv and skips the
pipeline, ~20 GPU min saved; the scoring rerun on the hidden test runs every stage, as in the source). SPEC_W stays 0.12:
the host ruled the PubChem src_spectral_library flag (NIST MSDC depositor included) allowed (760328, ~21 Nov).

    python EXP/EXP002/kernels/build_c114_pablo_v30.py
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / 'EXP/EXP002/kernels/src_pablodiegoo_0506_1123'
SRC_NB = SRC / 'enveda-casmi26-starter-notebook.ipynb'
SRC_SHA = 'a183882abe0b131581109455e1b704ec6d93f27fb99e7b5c2f07d40063e9c5af'
OLD = "COMMIT_MODE = 'smoke'         # 'smoke': the commit run ranks 12 visible molecules and draws every figure"
NEW = "COMMIT_MODE = 'fast'          # child-114: 'smoke' -> 'fast' (run mode only; the scoring rerun runs every stage)"
SLUG = 'enveda-exp002-c114-pablo-v30'
PUSH_MAX = 1_040_000   # Kaggle refuses notebooks above ~1 MiB (23 Nov: 1,086,706 refused, 1,035,217 accepted)
MSG = ('exp002 child-114 = public pablodiegoo/enveda-casmi26-starter-notebook v30 (public 0.506; independent rewrite of '
       'the 0.505 stack: dual-neural v1+v80, omni-adduct N-1c, D-L1 train anchors, dual-mode mass sync, ExtLib tier-2 '
       'rank-2 hedge, P5 -> FR 3-25, APRIOR, UNIQ 1.1, NPX, E180X), attributed fork; one run-mode edit (fast commit).')


def main():
    raw = SRC_NB.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SRC_SHA, 'pulled 0.506 notebook changed'
    nb = json.loads(raw.decode('utf-8'))
    parent = json.loads(raw.decode('utf-8'))
    cfg = ''.join(nb['cells'][1]['source'])
    for must in ('ENABLE_EXTLIB2 = False', 'EXTLIB_CROSS_ADDUCT = False', 'POP_W, SPEC_W, NP_W = 0.12, 0.12, 0.12',
                 'ENABLE_NPX = True', 'ENABLE_E180X = True', 'ENABLE_UNIQ = True', 'ENABLE_APRIOR = True'):
        assert must in cfg, must
    hits = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code' and OLD in ''.join(c['source'])]
    assert hits == [1], hits
    src = cfg.replace(OLD, NEW)
    assert src.count(NEW) == 1
    compile(src, 'cell1', 'exec')
    nb['cells'][1]['source'] = src.splitlines(keepends=True)
    meta0 = json.loads((SRC / 'kernel-metadata.json').read_text(encoding='utf-8'))
    assert meta0['enable_gpu'] and not meta0['enable_internet'] and meta0['machine_shape'] == 'NvidiaTeslaT4'
    assert all(meta0['dataset_sources']), 'an empty (private) dataset source'
    for owner, sub in (('rafiurrahman01', SLUG), ('rhrhrhrhrh', 'rhrh-' + SLUG)):
        out = ROOT / f'EXP/EXP002/kernels/{sub}'
        out.mkdir(parents=True, exist_ok=True)
        text = json.dumps(nb, indent=1, ensure_ascii=False) + chr(10)
        assert len(text.encode('utf-8')) < PUSH_MAX, len(text.encode('utf-8'))
        (out / f'{SLUG}.ipynb').write_text(text, encoding='utf-8')
        back = json.loads((out / f'{SLUG}.ipynb').read_text(encoding='utf-8'))
        diff = [i for i, (p, q) in enumerate(zip(parent['cells'], back['cells']))
                if ''.join(p['source']) != ''.join(q['source'])]
        assert diff == [1] and len(back['cells']) == len(parent['cells']), diff
        meta = {k: v for k, v in meta0.items() if k != 'id_no'}
        meta.update(id=f'{owner}/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True)
        (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2), encoding='utf-8')
        (out / 'message.txt').write_text(MSG, encoding='utf-8')
        print('built', out.relative_to(ROOT), 'changed cell', diff, len(text.encode('utf-8')), 'bytes')


if __name__ == '__main__':
    main()
