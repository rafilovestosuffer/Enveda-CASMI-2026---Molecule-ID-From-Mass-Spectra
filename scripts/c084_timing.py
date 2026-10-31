"""child-084 k4 full-size timing gate (D-2026-10-31-07), read on the laptop:
    python scripts/c084_timing.py reports/val/enveda-exp002-c084-m1-pcn15k-k4full
PASS (exit 0) iff the kernel log shows the forced rerun (C84_K4FULL), all 400 molecules through the pipeline
(processed_molecules 400) with no PubChem-channel fallback, the fragment check run (PARALLAX REPORT, not skipped on
runtime budget), MERGE applied, SUBMISSION READY, and the last log time <= 27,000 s. Prints every reading."""
import json
import re
import sys
from pathlib import Path

LIMIT_S = 27000


def main(d):
    d = Path(d)
    log = d / f'{d.name}.log'
    rows = json.loads(log.read_text(encoding='utf-8', errors='replace'))
    text = ''.join(r.get('data', '') for r in rows)
    last = max(float(r.get('time', 0)) for r in rows)
    pipe = (d / 'submission_pipeline.log').read_text(encoding='utf-8', errors='replace') if (d / 'submission_pipeline.log').exists() else ''
    both = text + '\n' + pipe
    m = re.search(r'"processed_molecules": (\d+)', both)
    checks = {
        'forced rerun marker': 'C84_K4FULL rerun forced' in text,
        'processed_molecules 400': bool(m) and m.group(1) == '400',
        'no PubChem fallback': 'PUBCHEM CHANNEL FAILED' not in both,
        'fragment check ran': 'PARALLAX REPORT' in text and 'skipped_due_to_runtime_budget' not in text,
        'MERGE applied': bool(re.search(r'MERGE \{"status": "applied"', text)),
        'SUBMISSION READY': 'SUBMISSION READY' in text,
        'no Traceback': 'Traceback' not in text,
        f'runtime <= {LIMIT_S} s': last <= LIMIT_S,
    }
    pc = re.findall(r'pubchem lists (\d+) (\d+)s', both)
    print(f'{d.name}: last log time {last:.0f} s ({last / 3600:.2f} h); pubchem stage {pc}; processed {m.group(1) if m else None}')
    for k, v in checks.items():
        print(('PASS ' if v else 'FAIL ') + k)
    ok = all(checks.values())
    print('C84 TIMING GATE', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
