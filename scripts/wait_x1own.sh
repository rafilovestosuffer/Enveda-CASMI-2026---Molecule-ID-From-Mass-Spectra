#!/usr/bin/env bash
# Supervisor chain 'x1own' (D-2026-12-03-01): wait for rafiurrahman01/enveda-x1own-train, download its small outputs to
# reports/val/x1own/ and print the PASS line. Read-only on Kaggle (no push, no submit). Gives up 4 Dec 12:00 UTC.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37 || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:$PATH" PYTHONIOENCODING=utf-8
K=rafiurrahman01/enveda-x1own-train; D=reports/val/x1own; mkdir -p $D
while [ "$(date -u +%Y%m%d%H)" -lt 2026120412 ]; do
  s=$(timeout 60 kaggle kernels status $K 2>&1 | tail -1); echo "$(date -u +%FT%TZ) $s" >> $D/wait.out
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*)
    timeout 900 kaggle kernels output $K -p $D --file-pattern '(\.json$|\.log$)' -o >> $D/wait.out 2>&1
    grep -h -o '"PASS": *[a-z]*' $D/*.json >> $D/wait.out 2>/dev/null; exit 0 ;;
  esac
  sleep 600
done
