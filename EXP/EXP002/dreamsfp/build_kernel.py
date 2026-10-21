"""Build a Kaggle TPU script kernel that runs dfp_train.py (embedded) on one or more configs.

usage: python build_kernel.py --slug enveda-exp002-dfp-tpu-smoke --owner rafiurrahman01 --phases phases.json [--gpu]
phases.json: list of cfg dicts (dfp_train DEFAULTS keys); they run in order, a failed phase stops the kernel.
The kernel attaches the public training code, spectrum cache and pool (ahmedberatozer, MIT), downloads the DreaMS
self-supervised checkpoint (Zenodo 10997887, CC BY 4.0; md5 checked) and writes outputs to /kaggle/working/dfp_out.
"""
import argparse, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DATASETS = ['ahmedberatozer/casmi26-training-code', 'ahmedberatozer/casmi26-spec-cache', 'ahmedberatozer/casmi26-v2-pool']

LAUNCHER = r'''# DreamsFP-v2 on a Kaggle TPU VM: launcher. Training code = dfp_train.py (embedded below, written to /tmp/dfpwork).
import os, sys, glob, json, subprocess, hashlib, time, urllib.request
T0 = time.time()
def log(*a):
    print(f'[{time.time() - T0:7.1f}s]', *a, flush=True)
def find_dir(marker):
    hits = sorted(glob.glob('/kaggle/input/**/' + marker, recursive=True), key=len)
    assert hits, f'not found: {marker}'
    return hits[0][:-len(marker)].rstrip('/')
TC = find_dir('casmi/traindata.py'); SC = find_dir('cache/spec_mz.npy') + '/cache'; PL = find_dir('pool_fp.npy')
log('training code', TC, '| spec cache', SC, '| pool', PL)
WORK = '/tmp/dfpwork'; os.makedirs(WORK + '/work', exist_ok=True)
for d, names in ((SC, ['spec_mz.npy', 'spec_it.npy', 'spec_off.npy', 'spec_meta.parquet', 'split.parquet']),
                 (PL, ['pool_meta.parquet', 'pool_fp.npy', 'fp_bits.npy', 'train_structs.parquet'])):
    for n in names:
        dst = f'{WORK}/work/{n}'
        if not os.path.exists(dst):
            os.symlink(os.path.join(d, n), dst)
CKPT = WORK + '/ssl_model.ckpt'
MD5 = '4deee91dd4486c2b6cbcde1f200b8f50'; SIZE = 1392710212
URLS = ['https://zenodo.org/records/10997887/files/ssl_model.ckpt?download=1',
        'https://huggingface.co/roman-bushuiev/DreaMS/resolve/main/ssl_model.ckpt']
def md5(p):
    h = hashlib.md5()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()
_att = [p for p in sorted(glob.glob('/kaggle/input/**/ssl_model.ckpt', recursive=True), key=len) if os.path.getsize(p) == SIZE]
if _att and not os.path.exists(CKPT):
    os.symlink(_att[0], CKPT); log('using attached', _att[0])
if not (os.path.exists(CKPT) and os.path.getsize(CKPT) == SIZE):
    for u in URLS:
        try:
            log('downloading', u); urllib.request.urlretrieve(u, CKPT); break
        except Exception as e:
            log('download failed', repr(e))
assert os.path.getsize(CKPT) == SIZE, os.path.getsize(CKPT)
m = md5(CKPT); log('ssl_model.ckpt md5', m); assert m == MD5, m
open(WORK + '/dfp_train.py', 'w').write(TRAIN_SRC)
subprocess.run('python -c "import torch, torch_xla, numba; print(torch.__version__, torch_xla.__version__)"', shell=True)
PHASES = json.loads(PHASES_JSON)
os.makedirs('/kaggle/working/dfp_out', exist_ok=True)
def find_file(name):
    hits = sorted(glob.glob('/kaggle/input/**/' + name, recursive=True), key=len)
    assert hits, f'not found: {name}'
    return hits[0]
for n, s in EXTRA_SRC.items():
    open(os.path.join(WORK, n), 'w').write(s)
def resolve(v):
    if isinstance(v, str) and v.startswith('__FIND__'):
        return find_file(v[len('__FIND__'):])
    if isinstance(v, str) and v.startswith('__DIR__'):
        return os.path.dirname(find_file(v[len('__DIR__'):]))
    if isinstance(v, dict):
        return {k: resolve(x) for k, x in v.items()}
    if isinstance(v, list):
        return [resolve(x) for x in v]
    return v
def wait_tpu_free(max_s=600):
    """A crashed phase's processes can hold the TPU for a while (r1i, 20 Oct: '/dev/vfio/0 busy'); wait until every
    vfio group opens, up to max_s. True = free (or no vfio devices)."""
    devs = sorted(glob.glob('/dev/vfio/[0-9]*')); t0 = time.time()
    while devs:
        busy = []
        for d in devs:
            try:
                os.close(os.open(d, os.O_RDWR))
            except OSError:
                busy.append(d)
        if not busy:
            return True
        if time.time() - t0 > max_s:
            log('TPU still busy:', busy); return False
        time.sleep(15)
    return True
for i, ph in enumerate(PHASES):
    ph = dict(ph, tc=TC, ssl_ckpt=ph.get('ssl_ckpt', CKPT), work=WORK, sc=SC, pool=PL)
    ph = {k: resolve(v) for k, v in ph.items()}
    cp = f'{WORK}/cfg_{i}.json'; json.dump(ph, open(cp, 'w'))
    if i > 0 and ph.get('device') == 'xla':
        log('TPU free before phase', i, wait_tpu_free())
    log(f'=== phase {i}: {ph["name"]}')
    entry = os.path.join(WORK, ph.get('entry', 'dfp_train.py'))
    p = subprocess.Popen([sys.executable, '-u', entry, '--cfg', cp], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, bufsize=1, env=dict(os.environ, PYTHONUNBUFFERED='1'))
    tail = []
    for line in p.stdout:
        print(line, end='', flush=True)
        tail = (tail + [line])[-50:]
    rc = p.wait()
    log(f'=== phase {i} exit {rc}')
    if rc != 0:
        open('/kaggle/working/dfp_out/FAILED_phase%d.txt' % i, 'w').write(''.join(tail))
        if not ph.get('continue_on_fail'):     # e.g. a training phase whose checkpoints a following eval phase reads
            break
log('launcher done')
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--slug', required=True); ap.add_argument('--owner', default='rafiurrahman01')
    ap.add_argument('--phases', required=True); ap.add_argument('--out', default='')
    ap.add_argument('--gpu', action='store_true', help='GPU T4 kernel instead of TPU (phases must use device cuda/cpu)')
    ap.add_argument('--cpu', action='store_true', help='CPU-only kernel (phases must use device cpu)')
    ap.add_argument('--no_internet', action='store_true', help='internet off (needs the SSL ckpt attached as a kernel source)')
    ap.add_argument('--extra_ds', default='', help='comma-separated extra dataset sources')
    ap.add_argument('--kernel_sources', default='', help='comma-separated kernel sources (owner/slug)')
    ap.add_argument('--extra_src', default='', help='comma-separated extra scripts (in this folder) written next to dfp_train.py')
    a = ap.parse_args()
    phases = json.load(open(a.phases))
    src = open(os.path.join(HERE, 'dfp_train.py'), encoding='utf-8').read()
    extra = {n: open(os.path.join(HERE, n), encoding='utf-8').read() for n in a.extra_src.split(',') if n}
    code = (f'TRAIN_SRC = {src!r}\nEXTRA_SRC = {extra!r}\nPHASES_JSON = {json.dumps(json.dumps(phases))}\n' + LAUNCHER)
    out = a.out or os.path.join(HERE, 'kernels', a.slug)
    os.makedirs(out, exist_ok=True)
    fn = a.slug.replace('-', '_') + '.py'
    open(os.path.join(out, fn), 'w', encoding='utf-8').write(code)
    meta = dict(id=f'{a.owner}/{a.slug}', title=a.slug.replace('-', ' '), code_file=fn, language='python',
                kernel_type='script', is_private=True, enable_gpu=bool(a.gpu), enable_tpu=not (a.gpu or a.cpu),
                enable_internet=not a.no_internet, dataset_sources=DATASETS + [d for d in a.extra_ds.split(',') if d],
                competition_sources=[], kernel_sources=[k for k in a.kernel_sources.split(',') if k], model_sources=[])
    if a.gpu:
        meta['machine_shape'] = 'NvidiaTeslaT4'
    json.dump(meta, open(os.path.join(out, 'kernel-metadata.json'), 'w'), indent=2)
    compile(code, fn, 'exec')
    print('built', out, fn, len(code), 'bytes;', len(phases), 'phases')


if __name__ == '__main__':
    main()
