#!/usr/bin/env bash
# D-2026-10-24-10: lean-NETSW probe (lean-NET + SWAP on the network parents, Rafi CPU). Smoke-check the commit run, wait for
# the full-size code-path test (t-leannetsw-full, EXP/EXP002/harness/read_codepath.py) to PASS, then from 2026-10-24T12:05Z
# insert its queue line right after lean-NET's line (both probes scored on one day when slots allow). Never submits.
# Launched by Task Scheduler (task EnvedaNetsw); relaunch after a reboot if no "leannetsw: queued" / "not queued" line exists.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) leannetsw: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
S=enveda-exp002-probe-lean-netsw
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-probe-lean-net \
  "RERUN False|lean-NET r2b ranker:|NET_APPLIED|NETSW_APPLIED|LEAN_PROBE_APPLIED" \
  "exp002 PROBE lean-NETSW: lean-NET candidates + SWAP products of the network parents, r2b order; read x127 vs lean-NET (D-2026-10-24-10). Not a final pick." \
  || { say "smoke failed: probe not queued"; exit 6; }
CP=reports/val/enveda-exp002-t-leannetsw-full/codepath.json
for i in $(seq 1 360); do
  [ -s "$CP" ] && break
  timeout 3000 .venv/Scripts/python.exe EXP/EXP002/harness/read_codepath.py >/dev/null 2>>tmp/chains/codepath_err.log
  [ -s "$CP" ] || sleep 600
done
P=$(.venv/Scripts/python.exe -c "import json; print(json.load(open('$CP')).get('passed'))" 2>/dev/null)
[ "$P" = True ] || { say "t-leannetsw-full not passed ($P): probe not queued"; exit 0; }
say "t-leannetsw-full PASS: $(.venv/Scripts/python.exe -c "import json; d = json.load(open('$CP')); print(json.dumps({k: d.get(k) for k in ('wall_h', 'net', 'netsw')}))")"
target=$(date -u -d "2026-10-24T12:05:00Z" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 300; done
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_netsw"
pos=$(.venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = [l for l in open(q, encoding='utf-8').read().splitlines() if l.strip()]
new = open(ql, encoding='utf-8').read().strip()
pos = next((i + 1 for i, l in enumerate(lines) if l.startswith('enveda-exp002-probe-lean-net|')), len(lines))
lines.insert(pos, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print(pos)
PY
)
say "queued $S at queue position $((pos + 1)) (right after lean-NET)"; cut -d'|' -f1 "$Q" | head -n 12 | tee -a "$LOG"
