#!/usr/bin/env bash
# 30 Nov 2026: exits when rafiurrahman01/enveda-exp002-c143-i1d-c138 leaves RUNNING/QUEUED (official CLI only). usage: watch_c143.sh [max_minutes]
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
end=$(( $(date +%s) + ${1:-480} * 60 ))
while [ "$(date +%s)" -lt "$end" ]; do
  s=$(kaggle kernels status rafiurrahman01/enveda-exp002-c143-i1d-c138 2>&1 | grep -v -i outdated | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) echo "$(date -u +%T) $s"; exit 0;; esac
  sleep 300
done
echo "$(date -u +%T) still: $s"
