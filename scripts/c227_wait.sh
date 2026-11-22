#!/usr/bin/env bash
# expA227 wait chain (22 Nov 2026): waits for rafiurrahman01/enveda-exp227-fragorder (CPU, pushed by hand 22 Nov),
# downloads expA227.json / expA227_ranks.csv / the log to reports/val/expA227 and writes the pre-registered reading line
# (reports/expA227_prereg_2026-11-22.md) to the push log. Never pushes, queues or submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c227: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
K=rafiurrahman01/enveda-exp227-fragorder
D=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b/reports/val/expA227; mkdir -p "$D"
s=""
for i in $(seq 1 400); do   # up to ~13 h
  s=$(timeout 120 kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 120
done
say "status: $s"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 900 kaggle kernels output "$K" -p "$D" -o >/dev/null 2>&1
  ls "$D"/*.log >/dev/null 2>&1 && break
  sleep 120
done
r=$(/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe -c "import json,sys; d=json.load(open(sys.argv[1])); print(json.dumps(d.get('reading')))" "$D/expA227.json" 2>/dev/null)
say "reading: ${r:-no expA227.json}"
