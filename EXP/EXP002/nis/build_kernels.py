"""expA184 Kaggle plumbing (D-2026-10-28-05; plan sec. 5): stages the k4-owned private dataset
shahedtheboss/enveda-nis-inputs in tmp/nis_ds/ and writes the k4 kernel folders under EXP/EXP002/nis/kernels/.

k4 cannot read rafiurrahman01 / rhrh kernel outputs, so every non-competition input is copied into the dataset with the
repo layout kept (EXP/..., reports/..., data/external/..., splits/, src/), plus a marker file. Each kernel copies the
dataset to /kaggle/working/root (unpacking any directory archive the upload made), links the competition parquet files
into root/data/raw/, installs the RDKit 2026.3.3 wheel (metric/rdkit-2026-3-3-wheel; same version as the laptop, so
InChIKey-based keys match the panel caches) when the image has another version, sets a fresh NUMBA_CACHE_DIR and runs
the nis script as a plain-Python subprocess (worker pools forked from Kaggle's Jupyter kernel can deadlock).
BOOT exports NIS_T0 (kernel start) so train_fragx / eval_nis count the whole session against the GPU-h caps. Kaggle CLI
2.2.4 archives each top-level folder with shutil.make_archive(<name>, fmt, root_dir=<folder>), i.e. entries relative to
the folder itself, so a leftover ROOT/<name>.tar is unpacked into ROOT/<name>/.
The S1 pilot writes to fragx_s1/ (not fragx/), so the train kernels, which attach it for the S1-PASS check, never resume
from the pilot's ckpt.pt. The eval kernel needs the line's GPU-h from Kaggle session accounting before this eval
(--line-gpu-hours, e.g. scripts/gpu_quota.py used-hours delta); without it the eval kernel refuses before BOOT.
Nothing is uploaded or pushed here. Upload / push (by Rafi or a later step):
    scripts/kg_k4.sh datasets create -p tmp/nis_ds --dir-mode tar      (later: datasets version -p tmp/nis_ds -m MSG --dir-mode tar)
    scripts/kg_k4.sh kernels push -p EXP/EXP002/nis/kernels/<slug>
    python EXP/EXP002/nis/build_kernels.py [--line-gpu-hours H]          (H only when the eval kernel is about to be pushed)
"""
import argparse
import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DS = ROOT / 'tmp/nis_ds'
KDIR = ROOT / 'EXP/EXP002/nis/kernels'
OWNER = 'shahedtheboss'
DATASET = f'{OWNER}/enveda-nis-inputs'
COMP = 'enveda-CASMI26-molecule-id-mass-spectra'
FILES = [
    'EXP/EXP002/nis/frag_atoms.py', 'EXP/EXP002/nis/build_nis.py', 'EXP/EXP002/nis/panels_nis.py',
    'EXP/EXP002/nis/model_fragx.py', 'EXP/EXP002/nis/train_fragx.py', 'EXP/EXP002/nis/eval_nis.py',
    'EXP/EXP002/nis/cell_nis.py',
    'EXP/EXP002/mfl/frag_v7c.py', 'EXP/EXP002/mfl/eval_mfl.py', 'EXP/EXP002/mfl/learned_fusion.py',
    'EXP/EXP002/rrf/build_train.py', 'EXP/EXP002/rrf/feats.py', 'EXP/EXP002/rrf/eval_rrf.py',
    'EXP/EXP002/nrr/eval_nrr.py', 'EXP/EXP002/harness/fwd_hold_eval.py', 'src/__init__.py', 'src/metric.py',
    'data/external/v2pool/pool_meta.parquet', 'data/external/v2pool/train_structs.parquet', 'splits/cv_v1.json',
    'reports/val/npx_contract/val_labels.csv', 'reports/val/npx_contract/query_manifest.parquet',
    'reports/val/enveda-exp002-npx-lib-full/submission.csv', 'reports/val/enveda-exp002-npx-dbdrop-full/submission.csv',
    'reports/val/mfl/cache.pkl', 'reports/val/mfl/eval_mfl.json', 'reports/val/mfl/hold_feats.parquet',
]
DIRS = ['reports/val/enveda-exp002-fwd-hold-h180']     # cands / mols + the ICE / GLACIER / E1 score json (FHE lists)

BOOT = r'''import glob, json, os, shutil, subprocess, sys, time
T0 = time.time()
os.environ['NIS_T0'] = str(T0)                                       # session clock for the GPU-h caps (subprocesses)
def log(*a): print(f'[{time.time() - T0:7.0f}s]', *a, flush=True)
def find(marker, key=len):
    hits = sorted(glob.glob('/kaggle/input/**/' + marker, recursive=True), key=key)
    return hits[0][:-len(marker)].rstrip('/') if hits else None
os.environ['NUMBA_CACHE_DIR'] = '/kaggle/working/numba_cache'
try:
    import rdkit; ok = rdkit.__version__ == '2026.03.3'
except ImportError:
    ok = False
if not ok:
    tag = f'cp{sys.version_info.major}{sys.version_info.minor}'
    whl = sorted([w for w in glob.glob('/kaggle/input/**/rdkit-*.whl', recursive=True) if tag in w],
                 key=lambda w: (0 if '2026.3.3' in os.path.basename(w) else 1, w))
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-index', '--no-deps', '--force-reinstall', whl[0]], check=True)
ROOT = '/kaggle/working/root'
if not os.path.exists(ROOT + '/EXP/EXP002/nis/build_nis.py'):
    ds = find('nis_ds_marker.json'); assert ds, 'dataset shahedtheboss/enveda-nis-inputs not attached'
    shutil.copytree(ds, ROOT, dirs_exist_ok=True)
    for arc in glob.glob(ROOT + '/*.tar') + glob.glob(ROOT + '/*.zip'):  # --dir-mode upload archives (top-level folders)
        shutil.unpack_archive(arc, arc[:-4]); os.remove(arc)                    # entries are relative to the folder itself
os.makedirs(ROOT + '/data/raw', exist_ok=True)
for n in ('train.parquet', 'test.parquet'):
    c = [p for p in glob.glob('/kaggle/input/**/' + n, recursive=True) if not p.startswith(ROOT)]
    if c and not os.path.exists(ROOT + '/data/raw/' + n):
        os.symlink(max(c, key=os.path.getsize), ROOT + '/data/raw/' + n)
def run(script, *args):
    log('run', script, *args)
    r = subprocess.run([sys.executable, '-u', f'{ROOT}/EXP/EXP002/nis/{script}', *map(str, args)])
    log(script, 'exit', r.returncode); assert r.returncode == 0, script
'''

BODY = {
    'enveda-exp184-s0-build': r'''prior = find('nis_s0/chunks/b00000.pkl')                      # optional: an earlier partial K1 output attached
args = ['--out', '/kaggle/working/nis_s0', '--workers', 4, '--budget-h', 10.5] + (['--resume-from', prior + '/nis_s0'] if prior else [])
run('frag_atoms.py', '--parity', 300)                               # S0 rule: mass-set parity with frag_v7c
run('build_nis.py', *args)
run('panels_nis.py', '--out', '/kaggle/working/nis_s0', '--workers', 4)
shutil.rmtree('/kaggle/working/nis_s0/chunks', ignore_errors=True)
shutil.rmtree('/kaggle/working/root', ignore_errors=True); shutil.rmtree('/kaggle/working/numba_cache', ignore_errors=True)
print(open('/kaggle/working/nis_s0/s0_counts.json').read())
''',
    'enveda-exp184-cpusmoke': r'''S0 = find('nis_s0/S0_DONE'); assert S0, 'K1 output not attached'
run('train_fragx.py', '--s0', S0 + '/nis_s0', '--out', '/kaggle/working/smoke', '--stage', 'smoke', '--limit', 500,
    '--batch', 10, '--steps', 50)                                    # 50 steps x 10 = 500 molecules once (CPU ~20 s/step)
shutil.rmtree('/kaggle/working/root', ignore_errors=True)
print(open('/kaggle/working/smoke/smoke.json').read())
''',
    'enveda-exp184-s1-pilot': r'''S0 = find('nis_s0/S0_DONE'); assert S0, 'K1 output not attached'
R = find('fragx_s1/ckpt.pt')                                         # optional: resume an interrupted pilot
run('train_fragx.py', '--s0', S0 + '/nis_s0', '--out', '/kaggle/working/fragx_s1', '--stage', 's1', '--seed', 0, '--epochs', 2,
    '--max-hours', 2.0, '--workers', 3, *(['--resume-dir', R + '/fragx_s1'] if R else []))
shutil.rmtree('/kaggle/working/root', ignore_errors=True)
print(open('/kaggle/working/fragx_s1/verdict.json').read())
''',
    'enveda-exp184-eval': r'''S0 = find('nis_s0/S0_DONE'); assert S0, 'K1 output not attached'
P = find('fragx_s1/verdict.json'); assert P, 'S1 pilot output (enveda-exp184-s1-pilot) not attached'
runs = {}
for p in glob.glob('/kaggle/input/**/fragx/verdict.json', recursive=True):
    v = json.load(open(p))
    if v['stage'] == 's2':
        runs[v['seed']] = os.path.dirname(p)
seeds = sorted(runs); assert seeds == list(range(len(seeds))) and seeds, runs    # seed 0 first; 1-2 when present
run('eval_nis.py', '--s0', S0 + '/nis_s0', '--runs', ','.join(runs[s] for s in seeds), '--out', '/kaggle/working/eval',
    '--pilot', P + '/fragx_s1', '--gpu-hours', LINE_GPU_H, '--lift-s2iii')   # D-2026-10-31-11; cap 13.5 by D-2026-10-31-13
shutil.rmtree('/kaggle/working/root', ignore_errors=True)
print(open('/kaggle/working/eval/eval_expA184.json').read())
''',
}
BODY['enveda-exp184-s1-cpu'] = r'''S0 = find('nis_s0/S0_DONE'); assert S0, 'K1 output not attached'
# D-2026-10-29-03: S1 on the TPU-VM host CPU (no GPU free), 16 torchrun ranks x 12 threads, gradients averaged per batch of 32
log('cpus', os.cpu_count())
env = dict(os.environ, NIS_THREADS='12', OMP_NUM_THREADS='12', MKL_NUM_THREADS='12', NUMBA_NUM_THREADS='1',
           TORCH_DEVICE_BACKEND_AUTOLOAD='0', PYTHONUNBUFFERED='1')
for k in [k for k in env if k.startswith('TPU_') or k.startswith('XLA_') or k == 'PJRT_DEVICE']:
    env.pop(k)
def trun(*args):
    log('torchrun', *args)
    r = subprocess.run([sys.executable, '-m', 'torch.distributed.run', '--standalone', '--nproc_per_node', '16',
                        f'{ROOT}/EXP/EXP002/nis/train_fragx.py', *map(str, args)], env=env)
    log('torchrun exit', r.returncode); assert r.returncode == 0
R = find('fragx_s1/ckpt.pt')                                         # optional: resume an interrupted pilot
if not R:   # mechanics check (not a gate reading): 1 epoch on 640 queries = 20 steps, outputs in a separate folder
    trun('--s0', S0 + '/nis_s0', '--out', '/kaggle/working/dist_check', '--stage', 's1', '--seed', 0, '--epochs', 1,
         '--limit', 640, '--max-hours', 8.0, '--workers', 2)
    print(open('/kaggle/working/dist_check/verdict.json').read())
trun('--s0', S0 + '/nis_s0', '--out', '/kaggle/working/fragx_s1', '--stage', 's1', '--seed', 0, '--epochs', 2,
     '--max-hours', 8.0, '--workers', 2, *(['--resume-dir', R + '/fragx_s1'] if R else []))
shutil.rmtree('/kaggle/working/root', ignore_errors=True)
print(open('/kaggle/working/fragx_s1/verdict.json').read())
'''
for k in (0, 1, 2):
    BODY[f'enveda-exp184-train-s{k}'] = (r'''S0 = find('nis_s0/S0_DONE'); assert S0, 'K1 output not attached'
P = find('fragx_s1/verdict.json'); assert P, 'S1 pilot output (enveda-exp184-s1-pilot) not attached'   # S1 must PASS
R = find('fragx/ckpt.pt')                                            # optional: resume an interrupted run of this seed
run('train_fragx.py', '--s0', S0 + '/nis_s0', '--out', '/kaggle/working/fragx', '--stage', 's2', '--seed', SEED, '--epochs', 12,
    '--patience', 2, '--max-hours', 3.0, '--workers', 3, '--pilot', P + '/fragx_s1', *(['--resume-dir', R + '/fragx'] if R else []))
os.remove('/kaggle/working/fragx/ckpt.pt') if os.path.exists('/kaggle/working/fragx/ckpt.pt') else None
shutil.rmtree('/kaggle/working/root', ignore_errors=True)
print(open('/kaggle/working/fragx/verdict.json').read())
''').replace('SEED', str(k))

GPU = {'enveda-exp184-s1-pilot', 'enveda-exp184-train-s0', 'enveda-exp184-train-s1', 'enveda-exp184-train-s2', 'enveda-exp184-eval'}
TPU = {'enveda-exp184-s1-cpu'}
PILOT = os.environ.get('NIS_PILOT', 'enveda-exp184-s1-cpu')   # D-2026-10-29-03: the S1 kernel S2 / eval attach
# (enveda-exp184-s1-pilot when the S1 pilot ran on GPU after the reset instead of the TPU host)                    # TPU VM only for its 224-core host; the trainer runs on CPU
SOURCES = {'enveda-exp184-s0-build': [], 'enveda-exp184-cpusmoke': ['enveda-exp184-s0-build'],
           'enveda-exp184-s1-cpu': ['enveda-exp184-s0-build'],
           'enveda-exp184-s1-pilot': ['enveda-exp184-s0-build'],
           'enveda-exp184-eval': ['enveda-exp184-s0-build', 'enveda-exp184-train-s0', 'enveda-exp184-train-s1',
                                  'enveda-exp184-train-s2', PILOT]}
for k in (0, 1, 2):
    SOURCES[f'enveda-exp184-train-s{k}'] = ['enveda-exp184-s0-build', PILOT]


def stage_dataset():
    if DS.exists():
        shutil.rmtree(DS)
    for f in FILES:
        (DS / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / f, DS / f)
    for d in DIRS:
        shutil.copytree(ROOT / d, DS / d, ignore=shutil.ignore_patterns('*.log', 'eval_report.txt'))
    (DS / 'nis_ds_marker.json').write_text(json.dumps(dict(rule='D-2026-10-28-05', files=FILES, dirs=DIRS), indent=1))
    (DS / 'dataset-metadata.json').write_text(json.dumps(dict(
        title='enveda-nis-inputs', id=DATASET, licenses=[dict(name='other')],
        description='expA184 FRAGX inputs (private): EXP/EXP002/nis code + imported modules, pool_meta, HOLD-180 / NPX panel '
                    'files, exclusion sources, mfl cache and hold_feats. Repo layout kept.'), indent=1))
    n = sum(1 for p in DS.rglob('*') if p.is_file()); mb = sum(p.stat().st_size for p in DS.rglob('*') if p.is_file()) / 2 ** 20
    print(f'staged {DS}: {n} files, {mb:.0f} MB')


def write_kernels(line_gpu_hours=None):
    for slug, body in BODY.items():
        d = KDIR / slug; d.mkdir(parents=True, exist_ok=True)
        code = slug.replace('-', '_') + '.py'
        head = f'# expA184 (D-2026-10-28-05) kernel {slug}: generated by EXP/EXP002/nis/build_kernels.py\n'
        if slug == 'enveda-exp184-eval':   # refuse before BOOT (no GPU time spent) when the line GPU-h is not set
            head += (f'LINE_GPU_H = {line_gpu_hours!r}   # Kaggle session accounting of the line before this eval\n'
                     "assert LINE_GPU_H is not None, 'regenerate with build_kernels.py --line-gpu-hours H'\n")
        (d / code).write_text(head + BOOT + body, encoding='utf-8')
        meta = dict(id=f'{OWNER}/{slug}', title=slug.replace('-', ' '), code_file=code, language='python',
                    kernel_type='script', is_private=True, enable_gpu=slug in GPU, enable_tpu=slug in TPU, enable_internet=False,
                    dataset_sources=[DATASET, 'metric/rdkit-2026-3-3-wheel'], competition_sources=[COMP],
                    kernel_sources=[f'{OWNER}/{s}' for s in SOURCES[slug]], model_sources=[])
        if slug in GPU:
            meta['machine_shape'] = 'NvidiaTeslaT4'
        (d / 'kernel-metadata.json').write_text(json.dumps(meta, indent=2) + '\n', encoding='utf-8')
        print('kernel', slug, 'GPU' if slug in GPU else 'CPU')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--line-gpu-hours', type=float, default=None)
    stage_dataset(); write_kernels(ap.parse_args().line_gpu_hours)
