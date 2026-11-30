#!/usr/bin/env bash
# 30 Nov 2026: prints one line per state change of child-138 / child-141 (account 1) and pushes child-142 (D-2026-11-30-05)
# as soon as account 1 has a free GPU session (never queues or submits). Idempotent: safe to restart. No MSYS `timeout`.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
K=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37/EXP/EXP002/kernels
declare -A last=()
for i in $(seq 1 200); do
  done_n=0
  for s in enveda-exp002-c138-ps512-genmf-rank3 enveda-exp002-c141-i1d-c136 enveda-exp002-c142-i1d-c137; do
    st=$(kaggle kernels status rafiurrahman01/$s 2>&1 | grep -v -i "outdated" | tail -1); st=${st##*KernelWorkerStatus.}; st=${st%\"}
    case "$st" in *404*|*"Not Found"*|*rror*Not*) st=NOT_PUSHED ;; esac
    if [ "$s" = enveda-exp002-c142-i1d-c137 ] && [ "$st" = NOT_PUSHED ]; then
      r=$(kaggle kernels push -p $K/$s 2>&1 | grep -v -i outdated | tail -1)
      case "$r" in *successfully*) st=PUSHED; echo "$(date -u +%FT%TZ) $s: pushed v1 (watcher)" >> reports/post_reset_push.log ;; *"session count"*) ;; *) st="PUSH_ERROR: ${r:0:120}" ;; esac
    fi
    [ "${last[$s]:-}" != "$st" ] && echo "$(date -u +%T) $s: $st" && last[$s]=$st
    case "$st" in COMPLETE|ERROR|CANCEL*) done_n=$((done_n + 1)) ;; esac
  done
  [ $done_n -eq 3 ] && exit 0
  sleep 120
done
