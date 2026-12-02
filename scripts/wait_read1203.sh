#!/usr/bin/env bash
# Supervisor chain 'read1203' (restart-safe: read-only). Polls every 10 min until read_1203.py exits 0 (P153B and child-153
# scored) or 3 Dec 20:00 UTC, then runs the daily frontier scan. Never submits, pushes or edits the queue.
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
while [ "$(date -u +%Y%m%d%H)" -lt 2026120320 ]; do
  r=$(timeout 300 python scripts/read_1203.py 2>&1); rc=$?
  echo "$(date -u +%FT%TZ) rc=$rc $(echo "$r" | head -1 | cut -c1-300)" >> reports/val/wait_read1203.out
  if [ $rc = 0 ]; then echo "$r" >> reports/val/wait_read1203.out; break; fi
  sleep 600
done
timeout 900 bash scripts/frontier_scan.sh > reports/val/frontier_scan_1203.txt 2>&1
exit 0
