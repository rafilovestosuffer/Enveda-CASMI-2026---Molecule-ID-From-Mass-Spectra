#!/usr/bin/env bash
# pcdeep-fp v2 is already pushed (20:51 UTC 21 Oct): smoke-check it and queue it (version 2) right before pcdis.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) pcdeep: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
S=enveda-exp002-probe-lean-pcdeep-fp; Q=reports/submit_queue.txt
SMOKE_WAIT_MIN=360 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-c053-c027-pcl "LEAN_PROBE_APPLIED|child-054 DreamsFP-v2|pcdeep-fp: CASMI_POP_LAM 0" \
  "exp002 PROBE pcdeep-fp: PubChem-only list alone ordered by FPNet A+B+DreamsFP-v2 r2b, popularity prior off; read vs pcsub-c027 0.043 (D-2026-10-22-04). Not a final pick." \
  || { say "$S smoke failed"; exit 6; }
QL=reports/val/$S/queue_line.txt
sed -i 's#^enveda-exp002-probe-lean-pcdeep-fp|1|#enveda-exp002-probe-lean-pcdeep-fp|2|#' "$QL"
grep -q "^$S|" "$Q" && exit 0
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_pcdeepfp"
.venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = open(q, encoding='utf-8').read().splitlines(); new = open(ql, encoding='utf-8').read().strip()
pos = [i for i, l in enumerate(lines) if 'probe-pcdis-c027' in l.split('|')[0]]
lines.insert(pos[0] if pos else 0, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
PY
say "queued $S (v2)"; cut -d'|' -f1,2 "$Q" | head -n 9 | tee -a "$LOG"
