# expA184 S1 pilot on a Colab T4 (D-2026-10-29-03 amended 30 Oct: the first free GPU). Runs inside the Colab kernel via
# `colab exec -f`: rejoin + md5-check the uploaded parts, unpack (nis_s0/ = k4 K1 output, root/ = enveda-nis-inputs repo
# layout), install RDKit / numba when missing, start train_fragx.py S1 detached (session clock NIS_T0 = now) and return.
import glob
import hashlib
import os
import subprocess
import sys
import time
import zipfile

J = '/content/nis'
want = open(f'{J}/parts/md5.txt').read().split()[0]
with open(f'{J}/nis.zip', 'wb') as f:
    for p in sorted(glob.glob(f'{J}/parts/nis.zip.part*')):
        f.write(open(p, 'rb').read())
h = hashlib.md5(open(f'{J}/nis.zip', 'rb').read()).hexdigest()
print('md5', h, 'OK' if h == want else 'MISMATCH', flush=True)
assert h == want
zipfile.ZipFile(f'{J}/nis.zip').extractall(J)
for arc in glob.glob(f'{J}/root/*.tar') + glob.glob(f'{J}/root/*.zip'):   # --dir-mode tar folders of the dataset
    import shutil
    shutil.unpack_archive(arc, arc[:-4]); os.remove(arc)
need = [m for m in ('rdkit', 'numba') if subprocess.run([sys.executable, '-c', f'import {m}']).returncode]
if need:
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q'] + need, capture_output=True, text=True)
    print('pip', need, r.returncode, r.stderr[-300:], flush=True)
env = dict(os.environ, NIS_T0=str(time.time()), NUMBA_CACHE_DIR=f'{J}/numba_cache', PYTHONUNBUFFERED='1')
log = open(f'{J}/s1.log', 'w')
p = subprocess.Popen([sys.executable, '-u', f'{J}/root/EXP/EXP002/nis/train_fragx.py', '--s0', f'{J}/nis_s0',
                      '--out', f'{J}/out/fragx_s1', '--stage', 's1', '--seed', '0', '--epochs', '2', '--max-hours', '0.5',
                      '--workers', '2'], stdout=log, stderr=subprocess.STDOUT, cwd=J, env=env, start_new_session=True)
print('started S1 pid', p.pid, flush=True)
