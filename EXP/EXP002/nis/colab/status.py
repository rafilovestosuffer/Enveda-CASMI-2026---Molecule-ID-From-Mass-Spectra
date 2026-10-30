# colab exec -f status.py: S1 log tail (no warning spam), process state, outputs zipped for download.
import glob
import os
import subprocess
import zipfile

J = '/content/nis'
lines = [l for l in open(f'{J}/s1.log', errors='replace').read().splitlines() if l.startswith('[') or 'Error' in l or 'Traceback' in l]
print('\n'.join(lines[-12:]))
print('running', subprocess.run('pgrep -fc train_fragx', shell=True, capture_output=True, text=True).stdout.strip())
out = f'{J}/out/fragx_s1'
if os.path.exists(f'{out}/verdict.json'):
    with zipfile.ZipFile(f'{J}/s1_out.zip', 'w', zipfile.ZIP_DEFLATED) as z:
        for p in glob.glob(f'{out}/*'):
            if not p.endswith(('ckpt.pt', '.tmp')):
                z.write(p, 'fragx_s1/' + os.path.basename(p))
        z.write(f'{J}/s1.log', 's1.log')
    print('s1_out.zip', os.path.getsize(f'{J}/s1_out.zip'))
