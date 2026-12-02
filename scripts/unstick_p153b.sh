#!/usr/bin/env bash
# If P153B is still QUEUED 45 min after its push (11:14 UTC) while child-153 runs, delete and re-push it as a fresh v1
# (memory kaggle-stuck-queued.md). Bytes unchanged. Output: reports/val/unstick_p153b.out
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37 || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8
K=rafiurrahman01/enveda-exp002-p153b-exp375
for i in $(seq 1 40); do
  s=$(timeout 60 kaggle kernels status $K 2>&1 | tail -1)
  echo "$(date -u +%FT%TZ) $s"
  case "$s" in *QUEUED*) ;; *) exit 0 ;; esac
  [ "$(date -u +%H%M)" -ge 1200 ] && break
  sleep 120
done
echo "$(date -u +%FT%TZ) still QUEUED -> delete + re-push"
timeout 120 kaggle kernels delete $K -y 2>&1 | tail -1
sleep 30
timeout 300 kaggle kernels push -p EXP/EXP002/kernels/enveda-exp002-p153b-exp375 2>&1 | tail -1
