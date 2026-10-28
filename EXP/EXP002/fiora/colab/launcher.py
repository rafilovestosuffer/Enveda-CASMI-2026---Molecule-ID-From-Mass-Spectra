# Runs inside the Colab kernel (colab exec -f): unpack the bundle, install deps, start job.py detached, return.
# CPU sharding: env SHARDS='lo-hi' (inclusive) and NSHARD start one job.py per shard on this VM.
import os
import subprocess
import sys
import zipfile

J = '/content/fiora_job'
for z in ('bundle.zip', 'inputs.zip'):
    with zipfile.ZipFile(f'{J}/{z}') as f:
        f.extractall(J)
try:
    import torch  # noqa: F401
except ImportError:
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'torch', '--index-url', 'https://download.pytorch.org/whl/cpu'],
                       capture_output=True, text=True)
    print('pip torch-cpu', r.returncode, r.stderr[-400:])
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit', 'torch_geometric==2.6.1', 'pyteomics==4.7.5',
                    'treelib==1.7.1', 'lark==1.2.2', 'appdirs==1.4.4', 'dill', 'torchmetrics', 'pandas', 'pyarrow', 'fastobo'],
                   capture_output=True, text=True)
print('pip deps', r.returncode, r.stderr[-400:])
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', 'spectrum_utils==0.4.2'], capture_output=True, text=True)
print('pip spectrum_utils', r.returncode, r.stderr[-400:])
lo, hi = map(int, os.environ.get('SHARDS', '0-0').split('-'))
for s in range(lo, hi + 1):
    env = dict(os.environ, SHARD=str(s), NSHARD=os.environ.get('NSHARD', '1'), OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
               TORCH_DEVICE_BACKEND_AUTOLOAD='0')
    log = open(f'{J}/job_{s}.log', 'w')
    p = subprocess.Popen([sys.executable, '-u', f'{J}/job.py'], stdout=log, stderr=subprocess.STDOUT, cwd=J, env=env,
                         start_new_session=True)
    print('started shard', s, 'pid', p.pid)
