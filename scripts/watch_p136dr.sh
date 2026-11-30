#!/usr/bin/env bash
# Waits for the P136D / P136R commit runs (D-2026-12-01-01 / -02) to leave QUEUED/RUNNING; prints final statuses.
end=$(( $(date +%s) + ${1:-240} * 60 ))
while [ "$(date +%s)" -lt "$end" ]; do
  a=$(kaggle kernels status rafiurrahman01/enveda-exp002-p136d-vnewpsdfp 2>/dev/null | grep -o 'KernelWorkerStatus\.[A-Z_]*' | tail -1)
  b=$(kaggle kernels status rafiurrahman01/enveda-exp002-p136r-vnewpsdfp1 2>/dev/null | grep -o 'KernelWorkerStatus\.[A-Z_]*' | tail -1)
  echo "$(date -u +%T) P136D $a P136R $b"
  case "$a$b" in *RUNNING*|*QUEUED*|"") sleep 300;; *) echo "both done"; exit 0;; esac
done
echo timeout
