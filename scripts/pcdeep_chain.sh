#!/usr/bin/env bash
# D-2026-10-22-04: push pcdeep-fp v2 when a CPU slot frees, smoke-check both pcdeep probes, insert them in the queue
# right before the pcdis probe line (= first two 23 Oct slots). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) pcdeep: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
for i in $(seq 1 120); do
  r=$(kaggle kernels push -p EXP/EXP002/kernels/probe_lean_pcdeep_fp 2>&1 | tail -1)
  case "$r" in *"version 2 successfully"*|*"version 3 successfully"*) say "pcdeep-fp pushed: $r"; break ;; esac
  sleep 600
done
sleep 120
Q=reports/submit_queue.txt
for v in pop fp; do
  S=enveda-exp002-probe-lean-pcdeep-$v
  SMOKE_WAIT_MIN=360 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c053-c027-pcl "LEAN_PROBE_APPLIED|child-054 DreamsFP-v2" \
    "exp002 PROBE pcdeep-$v: PubChem-only list alone ordered by FPNet A+B+DreamsFP-v2 r2b$([ $v = fp ] && echo ', popularity prior off'); read vs pcsub-c027 0.043 (D-2026-10-22-04). Not a final pick." \
    || { say "$S smoke failed"; continue; }
  QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
  grep -q "^$ID|" "$Q" && continue
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_pcdeep"
  .venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = open(q, encoding='utf-8').read().splitlines(); new = open(ql, encoding='utf-8').read().strip()
pos = [i for i, l in enumerate(lines) if 'probe-pcdis-c027' in l.split('|')[0]]
pos = pos[0] if pos else 0
lines.insert(pos, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
PY
  say "queued $ID"; cut -d'|' -f1 "$Q" | head -n 8 | tee -a "$LOG"
done
