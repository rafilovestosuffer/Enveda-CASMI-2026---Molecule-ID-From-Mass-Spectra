"""Build the expA188 S1 Kaggle script kernel (rafiurrahman01): s01_simulate.py with the NPX and frozen-CV novel-holdout
key lists embedded and fixed arguments. The image is pinned to child-084's docker_image (Python 3.13);
E1's cp312 RDKit 2025.3.6 wheel is swapped for the same release's cp313 wheel from the v4g assets in-kernel.

    python EXP/EXP002/simfp/s01_build.py smoke   -> kernels/enveda-exp002-simfp-s01-smoke (CPU, 200 structures)
    python EXP/EXP002/simfp/s01_build.py full    -> kernels/enveda-exp002-simfp-s01 (T4, 60,000 structures)
"""
import base64, json, os, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DS = ['rafiurrahman01/enveda-glacier-ft', 'ahmedberatozer/casmi26-iceberg', 'ahmedberatozer/casmi26-training-code',
      'ahmedberatozer/casmi26-spec-cache', 'ahmedberatozer/casmi26-v2-pool',
      'dmitriigluzdov/casmi26-attributed-v4g-reproduction-assets']
MODES = {'smoke': ('enveda-exp002-simfp-s01-smoke', False, ['--n', '200', '--device', 'cpu', '--budget', '2400']),
         'full': ('enveda-exp002-simfp-s01', True, ['--n', '60000', '--device', 'cuda', '--budget', '9000'])}


def main():
    slug, gpu, args = MODES[sys.argv[1]]
    npx = json.load(open(os.path.join(HERE, 'npx_keys.json')))
    novel = json.load(open(os.path.join(HERE, 'novel_keys.json')))
    assert len(npx) == 250 and len(novel) == 41372
    z = base64.b64encode(zlib.compress(json.dumps(novel).encode(), 9)).decode()
    src = open(os.path.join(HERE, 's01_simulate.py'), encoding='utf-8').read()
    head = (f'import sys\nsys.argv = {["s01_simulate.py"] + args!r}\nNPX_KEYS = {npx!r}\nNOVEL_Z = {z!r}\n'
            "import os\nos.environ.setdefault('OUT_DIR', '/kaggle/working/simfp')\n")
    code = head + src
    compile(code, slug, 'exec')
    out = os.path.join(HERE, 'kernels', slug); os.makedirs(out, exist_ok=True)
    fn = slug.replace('-', '_') + '.py'
    open(os.path.join(out, fn), 'w', encoding='utf-8').write(code)
    c084 = json.load(open(os.path.join(ROOT, 'EXP/EXP002/kernels/c084_m1_pcn15k/kernel-metadata.json')))
    meta = dict(id=f'rafiurrahman01/{slug}', title=slug.replace('-', ' '), code_file=fn, language='python',
                kernel_type='script', is_private=True, enable_gpu=gpu, enable_tpu=False, enable_internet=False,
                dataset_sources=DS, competition_sources=[], kernel_sources=[], model_sources=[],
                docker_image=c084['docker_image'])
    if gpu:
        meta['machine_shape'] = 'NvidiaTeslaT4'
    json.dump(meta, open(os.path.join(out, 'kernel-metadata.json'), 'w'), indent=2)
    print('built', out, fn, len(code), 'bytes')


if __name__ == '__main__':
    main()
