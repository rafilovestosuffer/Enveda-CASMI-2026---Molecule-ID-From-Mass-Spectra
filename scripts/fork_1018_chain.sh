#!/usr/bin/env bash
# Verbatim public forks child-049 (SpectraForge) and child-050 (seyitkaangunes N1A), pushed on Rafi 18 Oct ~07:05 UTC
# (D-2026-10-18-09). Wait for both commits, check the outputs, then rebuild reports/submit_queue.txt so 19 Oct starts with
# c049, c050, child-047, pcdemote, pcdis (probe-arbiter -> reports/submit_queue_hold_arbiter.txt). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }
declare -A MSG=(
 [enveda-exp002-c049-spectraforge]="exp002 child-049 = verbatim fork of mayankraaz SpectraForge (title claims 0.458+; dual-gate PubChem promotion, library shield, engine-2 runner-up); public calibration, D-2026-10-18-09"
 [enveda-exp002-c050-seyit-n1a]="exp002 child-050 = verbatim fork of seyitkaangunes E006 + N1A + CC BY ChEBI (claims 0.452); public calibration, D-2026-10-18-09")
ok=()
for S in enveda-exp002-c049-spectraforge enveda-exp002-c050-seyit-n1a; do
  for i in $(seq 1 150); do
    s=$(kaggle kernels status "rafiurrahman01/$S" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$S FAILED: $s"; continue 2 ;; esac
    sleep 120
  done
  D=reports/val/$S; mkdir -p "$D"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 kaggle kernels output "rafiurrahman01/$S" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  [ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$S missing csv/log"; continue; }
  grep -q "Traceback" "$L" && { say "$S Traceback in log"; continue; }
  chk=$(.venv/Scripts/python.exe -c "
import pandas as pd
s = pd.read_csv('$D/submission.csv', dtype=str, keep_default_na=False)
n = s.smiles.str.split(';').map(len)
print(len(s), int((n > 25).sum()), int((s.smiles.str.strip() == '').sum()), int(s.molecule_id.is_unique))")
  read -r rows over empty uniq <<< "$chk"
  [ "$rows" = 400 ] && [ "$over" = 0 ] && [ "$empty" = 0 ] && [ "$uniq" = 1 ] || { say "$S bad csv: $chk"; continue; }
  v=$(kaggle kernels list --mine --page-size 50 2>/dev/null | grep -c "$S" >/dev/null; echo 1)
  echo "$S|1|$D/submission.csv|${MSG[$S]}" > "$D/queue_line.txt"
  ok+=("$S"); say "$S smoke OK (rows $rows); queue line written"
done
.venv/Scripts/python.exe - "${ok[@]}" <<'PY'
import sys
from pathlib import Path
q, hold = Path('reports/submit_queue.txt'), Path('reports/submit_queue_hold_arbiter.txt')
lines = [l for l in q.read_text(encoding='utf-8').splitlines() if l.strip()]
arb = [l for l in lines if 'probe-arbiter-top1' in l]
if arb:
    hold.write_text((hold.read_text(encoding='utf-8') if hold.exists() else '') + '\n'.join(arb) + '\n', encoding='utf-8')
lines = [l for l in lines if 'probe-arbiter-top1' not in l]
new = []
for s in sys.argv[1:]:
    ql = Path(f'reports/val/{s}/queue_line.txt').read_text(encoding='utf-8').strip()
    if not any(l.split('|')[0].endswith(s) for l in lines):
        new.append(ql)
first = ['c047-c027-e2deep', 'probe-pcdemote-c027', 'probe-pcdis-c027']
rank = lambda l: next((i for i, k in enumerate(first) if k in l.split('|')[0]), len(first))
lines = new + sorted(lines, key=rank)
q.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('\n'.join(l.split('|')[0] for l in lines))
PY
say "queue rebuilt for 19 Oct: $(cut -d'|' -f1 "$Q" | head -5 | tr '\n' ' ')"
exit 0
