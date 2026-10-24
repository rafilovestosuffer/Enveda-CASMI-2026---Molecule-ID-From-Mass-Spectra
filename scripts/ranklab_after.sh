#!/usr/bin/env bash
# D-2026-10-24-26: lab v12 (candidate-level dump of SPEC u MS2DeepScore generation, 250 NP + 500 NP-library class-3 queries),
# 4 rhrh CPU shards: push (guarded), wait, fetch small outputs, run EXP/EXP002/harness/rank_lab.py (rankers fitted on the
# NP-library queries, tested once on the NP examples) -> reports/val/ranklab.json. Never queues or submits. Supervisor-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) ranklab: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
for s in 0 1 2 3; do
  KD=EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-ranklab-s$s
  if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
    for i in $(seq 1 60); do
      o=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
      case "$o" in *successfully*) say "pushed s$s"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused (s$s): $o"
      sleep 600
    done
  else say "restart guard: s$s already pushed"; fi
done
for s in 0 1 2 3; do
  bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-ranklab-s$s reports/val/ranklab-s$s rhrh > tmp/chains/ranklab_fetch_s$s.log 2>&1
done
r=$(.venv/Scripts/python.exe EXP/EXP002/harness/rank_lab.py 2>&1 | tail -1)
say "reading (D-2026-10-24-26): $r"
