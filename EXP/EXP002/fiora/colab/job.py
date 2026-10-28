"""expA185 (D-2026-10-29-01) on a Colab T4: score tmp/fiora_job inputs with the unchanged FIORA-OS scorer.

Colab is Python 3.13 / Torch 2.11, so the bundle's cp312 wheels cannot install. Dependencies come from PyPI instead
(online VM), and only the scorer's offline wheel-install call is bypassed; scoring and similarity code are unchanged.
Colab mounts /kaggle read-only, so the SHA-checked scorer source is loaded with only its two Kaggle path strings
(/kaggle/input, /kaggle/working) remapped to /content/fiora_job.
Writes /content/fiora_job/out/scores_<SHARD>.json (+ .meta.json, .details.json) as checkpoints after every molecule.
No T4 was free on 29 Oct, so it also runs on CPU: SHARD / NSHARD env split the molecules round-robin, one thread each.
"""
import hashlib
import json
import os
import subprocess
import sys
import time

JOB = '/content/fiora_job'
BUNDLE = f'{JOB}/casmi26-fiora-os-v1'
OUT = f'{JOB}/out'
BUDGET = float(os.environ.get('FIORA_BUDGET', 6 * 3600))
SHARD, NSHARD = int(os.environ.get('SHARD', 0)), int(os.environ.get('NSHARD', 1))


def main():
    os.makedirs(OUT, exist_ok=True)
    man = json.load(open(f'{BUNDLE}/INTEGRATION_MANIFEST.json'))
    for e in man:
        h = hashlib.sha256(open(f'{BUNDLE}/{e["path"]}', 'rb').read()).hexdigest()
        assert h == e['sha256'], ('scorer hash mismatch', e['path'])
    print('scorer sha256 OK', flush=True)
    import types
    src = open(f'{BUNDLE}/scorer/fiora_score.py').read()
    assert src.count("'/kaggle/input/**/casmi26-fiora-os-v1'") == 1 and src.count("'/kaggle/working/fiora_site'") == 1
    src = src.replace("'/kaggle/input/**/casmi26-fiora-os-v1'", f"'{JOB}/**/casmi26-fiora-os-v1'")
    src = src.replace("'/kaggle/working/fiora_site'", f"'{JOB}/fiora_site'")
    fs = types.ModuleType('fiora_score'); fs.__file__ = f'{BUNDLE}/scorer/fiora_score.py'
    sys.modules['fiora_score'] = fs
    exec(compile(src, fs.__file__, 'exec'), fs.__dict__)
    real_run = fs.subprocess.run

    def run(cmd, *a, **k):  # bypass only the offline cp312 wheel install
        if '--no-index' in cmd and '--target' in cmd:
            return subprocess.CompletedProcess(cmd, 0, '', '')
        return real_run(cmd, *a, **k)
    fs.subprocess.run = run
    import pandas as pd
    import torch
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    if dev == 'cpu':
        torch.set_num_threads(1)
    fs.setup(dev)
    print('torch', torch.__version__, dev, 'shard', SHARD, '/', NSHARD, flush=True)
    queries = pd.read_parquet(f'{JOB}/queries.parquet')
    cands = json.load(open(f'{JOB}/cands.json'))
    cands = {m: c for i, (m, c) in enumerate(sorted(cands.items())) if i % NSHARD == SHARD}
    queries = queries[queries.molecule_id.isin(set(cands))]
    print('queries', len(queries), 'molecules', len(cands), 'candidates', sum(map(len, cands.values())), flush=True)
    t0 = time.time()
    fs.score_candidates(queries, cands, max_cands=100000, log_every=25, deadline=t0 + BUDGET,
                        checkpoint_path=f'{OUT}/scores_{SHARD}.json')
    open(f'{OUT}/DONE_{SHARD}', 'w').write(f'{time.time() - t0:.0f}\n')


if __name__ == '__main__':
    main()
