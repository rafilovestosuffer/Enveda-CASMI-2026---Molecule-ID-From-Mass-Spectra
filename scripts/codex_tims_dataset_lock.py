"""Resolve diagnostic dataset versions through the official CLI, without downloading data."""
import concurrent.futures
import datetime
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def resolve(source):
    p = subprocess.run(['kaggle', 'datasets', 'status', source, '--format',
                        'json(current_version_number)'], capture_output=True, text=True, check=True)
    version = json.loads(p.stdout)['current_version_number']
    if not isinstance(version, int) or version < 1:
        raise ValueError('Invalid dataset version')
    return source + '/' + str(version)

if __name__ == '__main__':
    meta = json.loads((ROOT / 'EXP/EXP002/kernels/codex_class3_tims_smoke/kernel-metadata.json').read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        sources = sorted(pool.map(resolve, meta['dataset_sources']))
    dest = ROOT / 'reports/codex_research_2026-10-17/tims_dataset_lock.json'
    dest.write_text(json.dumps(dict(dataset_sources=sources,
        captured_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        method='official kaggle datasets status CLI'), indent=2))
    print('Locked', len(sources), 'dataset versions:', dest)
