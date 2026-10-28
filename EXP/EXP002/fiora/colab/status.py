# colab exec -f status.py: per-shard last log line, live job count, finished shards; also zips the checkpoints.
import glob
import os
import subprocess
import zipfile

J = '/content/fiora_job'
for f in sorted(glob.glob(f'{J}/job_*.log'), key=lambda p: int(p.split('_')[-1][:-4])):
    lines = open(f, errors='replace').read().strip().splitlines()
    print(os.path.basename(f), (lines[-1] if lines else '')[:150])
print('running', subprocess.run('pgrep -fc "job.py"', shell=True, capture_output=True, text=True).stdout.strip())
print('done', len(glob.glob(f'{J}/out/DONE_*')))
with zipfile.ZipFile(f'{J}/out.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for p in glob.glob(f'{J}/out/scores_*.json') + glob.glob(f'{J}/out/scores_*.meta.json') + glob.glob(f'{J}/out/DONE_*'):
        z.write(p, os.path.basename(p))
print('out.zip', os.path.getsize(f'{J}/out.zip'))
