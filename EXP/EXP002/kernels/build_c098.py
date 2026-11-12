"""D-2026-11-09-02: child-098 = child-096 (Pick B) + the public external-library rank-1 overlay at TAU 0.80 (expA196 PASS,
D-2026-11-09-01). The overlay cell is alexchilton's 'CASMI26 LB 0.484 | Peaks to Structures + ExtLib' code cell 14 verbatim
(ozertuu's overlay with TAU 0.80, K 4, 10 ppm + 0.002 Da, library_max >= 0.90 protection read from
frozen_candidate_evidence.parquet, which child-096's frozen pipeline writes). It is inserted after the v8 mass rank-1 cell (the
last cell that rewrites submission.csv) and before the audit cell. Datasets added: takumuhata/casmi26-extlib and
samartalwar/casmi-2026-spectral-library-massbankharmonized. Every other code cell is byte-identical to child-096.

    python EXP/EXP002/kernels/build_c098.py   (PUB_DIR, default <main checkout>/tmp/pub_1109, holds alexchilton's notebook)
      -> c098_mb45_extlib   rafiurrahman01, COMMIT_MODE 'smoke' (the commit run is the runtime check on 12 visible molecules;
                            the scoring rerun runs every stage in full). Built from child-096's smoke build (k4_c096_smoke),
                            which differs from the submitted child-096 only in COMMIT_MODE."""
import json, os, glob
from pathlib import Path
K = Path(__file__).resolve().parent
PUB = os.environ.get('PUB_DIR', 'C:/Users/Rafi/Desktop/ENVEDA-CASMI/tmp/pub_1109')
SLUG = 'enveda-exp002-c098-mb45-extlib'
DS = ['takumuhata/casmi26-extlib', 'samartalwar/casmi-2026-spectral-library-massbankharmonized']
MSG = ('exp002 child-098 = child-096 (child-086 + v8 mass prior + PubChem M45 band) + external-library rank-1 overlay '
       '(ozertuu/alexchilton ExtLib, TAU 0.80, K 4, library_max >= 0.9 protected; takumuhata extlib + MassBank harmonized); '
       'expA196 PASS: HOLD-180 false fires 0/1200, NP precision 0.929, NPX dbdrop +0.240 [+0.200, +0.280]; D-2026-11-09-02')
src = lambda c: ''.join(c['source'])


def main():
    alex = json.loads(open(glob.glob(PUB + '/alexchilton_casmi26-lb-0-484-peaks-to-structures-extlib/*.ipynb')[0], encoding='utf-8').read())
    A = [c for c in alex['cells'] if c['cell_type'] == 'code']
    ov = src(A[14])
    assert ov.lstrip().startswith('# ===== 0.500 APEX OVERLAY') and ov.count('TAU = 0.80') == 1 and ov.count('LIB_TAU = 0.90') == 1
    assert ov.count("frozen_candidate_evidence.parquet") == 1 and ov.rstrip().endswith("print('[apex-extlib] overlay failed; existing submission preserved.')")
    nb = json.loads((K / 'k4_c096_smoke/enveda-exp002-c096-m1-midx-nens-mass-mb45-smoke.ipynb').read_text(encoding='utf-8'))
    meta = json.loads((K / 'c096_m1_midx_nens_mass_mb45/kernel-metadata.json').read_text(encoding='utf-8'))
    code_idx = [i for i, c in enumerate(nb['cells']) if c['cell_type'] == 'code']
    code0 = [src(nb['cells'][i]) for i in code_idx]
    assert len(code0) == 15 and code0[13].startswith('# ── v8 · mass rank-1 rule') and code0[14].startswith('# What each layer did')
    assert "COMMIT_MODE = 'smoke'" in code0[0] and 'frozen_candidate_evidence.parquet' in code0[4]
    cell = dict(cell_type='code', execution_count=None, metadata={}, outputs=[], source=ov.splitlines(True))
    nb['cells'].insert(code_idx[13] + 1, cell)
    code1 = [src(c) for c in nb['cells'] if c['cell_type'] == 'code']
    assert code1[:14] == code0[:14] and code1[14] == ov and code1[15:] == code0[14:]
    for s in code1:
        compile(s, 'cell', 'exec')
    out = K / 'c098_mb45_extlib'; out.mkdir(exist_ok=True)
    (out / f'{SLUG}.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    assert not set(DS) & set(meta['dataset_sources'])
    meta.update(id=f'rafiurrahman01/{SLUG}', title=SLUG.replace('-', ' '), code_file=f'{SLUG}.ipynb', is_private=True,
                dataset_sources=meta['dataset_sources'] + DS)
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    (out / 'message.txt').write_text(MSG + '\n', encoding='utf-8')
    print('built', out.name, '| code cells', len(code1), '| datasets', len(meta['dataset_sources']))


if __name__ == '__main__':
    main()
