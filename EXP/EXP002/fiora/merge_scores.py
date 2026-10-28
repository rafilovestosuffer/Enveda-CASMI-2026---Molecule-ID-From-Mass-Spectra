"""expA185: merge the Colab shard checkpoints (out.zip from colab/status.py) into reports/val/fiora/scores.json.
    python EXP/EXP002/fiora/merge_scores.py reports/val/fiora/out.zip
"""
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reports/val/fiora'


def main(path):
    scores, meta, done = {}, {}, []
    with zipfile.ZipFile(path) as z:
        for n in sorted(set(z.namelist())):  # status.py's glob also packs details / duplicate meta files
            if n.startswith('DONE_'):
                done.append(int(n[5:]))
            elif n.endswith('.meta.json'):
                meta[n] = json.loads(z.read(n))
            elif re.fullmatch(r'scores_\d+\.json', n):
                part = json.loads(z.read(n))
                assert not set(part) & set(scores), 'shards overlap'
                scores.update(part)
    tot = {k: sum(m[k] for m in meta.values()) for k in ('predictions', 'candidates', 'valid_scores', 'unsupported_rows',
                                                          'energy_rejected_rows', 'empty_spectra_rows', 'finished_molecules')}
    tot.update(shards=len(meta), done=sorted(done), timed_out=sum(m['timed_out'] for m in meta.values()),
               errors=sum(len(m['errors']) for m in meta.values()))
    (OUT / 'scores.json').write_text(json.dumps(scores))
    (OUT / 'scores_meta.json').write_text(json.dumps(tot, indent=1))
    print(json.dumps(tot))


if __name__ == '__main__':
    main(sys.argv[1])
