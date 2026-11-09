"""expA196 (D-2026-11-09-01): external-library overlay lab, one Kaggle CPU kernel (internet off, 0 GPU-h).
    python EXP/EXP002/extlib/expA196/build.py ; kaggle kernels push -p EXP/EXP002/extlib/expA196/k
Kernel = H_KEYS (HOLD-180's 1,200 keys, h_ik14.json) + lab_body.py (the public overlay's matching code, verbatim).
Output: extlib_matches.parquet, per molecule the best K >= 4 match (cosine, peaks, SMILES, key, source) overall and per source."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent


def main():
    H = json.load(open(HERE / 'h_ik14.json'))
    assert len(H) == 1200
    src = f'H_KEYS = {H!r}\n' + (HERE / 'lab_body.py').read_text(encoding='utf-8')
    compile(src, 'extlib_lab.py', 'exec')
    out = HERE / 'k'; out.mkdir(exist_ok=True)
    (out / 'extlib_lab.py').write_text(src, encoding='utf-8')
    meta = dict(id='rafiurrahman01/enveda-exp196-extlib-lab', title='enveda exp196 extlib lab', code_file='extlib_lab.py',
                language='python', kernel_type='script', is_private=True, enable_gpu=False, enable_tpu=False, enable_internet=False,
                dataset_sources=['takumuhata/casmi26-extlib', 'samartalwar/casmi-2026-spectral-library-massbankharmonized'],
                competition_sources=['enveda-CASMI26-molecule-id-mass-spectra'], kernel_sources=[], model_sources=[])
    (out / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
    print('built', out, '| H keys', len(H))


if __name__ == '__main__':
    main()
