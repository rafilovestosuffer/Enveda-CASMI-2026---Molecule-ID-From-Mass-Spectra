#!/usr/bin/env bash
# CPU analyses that need the nospece2 panel: hedge_study (expA80 FINAL, pre-registered) and arbiter_data (expA82, adds the
# in-pool class). Waits until after_nospece2.sh has run the c028 gate (so the panel is downloaded). Report only.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 240); do [ -s reports/val/c028_gate.json ] && break; sleep 300; done
# serialize behind c029_gate.py (it replays nospece2 too and rewrites the shared fragment cache); fall back after ~2 h
for i in $(seq 1 24); do [ -s reports/val/c029_gate.json ] && break; sleep 300; done
[ -d reports/val/enveda-exp002-npx-nospece2-ccby/npx/stage_cache ] || { say "nospece2 panel missing: analyses skipped"; exit 2; }
r=$(.venv/Scripts/python.exe EXP/EXP002/harness/hedge_study.py 2>&1 | head -1)
say "hedge_study (expA80) done: $r -> reports/val/hedge_study.json"
.venv/Scripts/python.exe EXP/EXP002/harness/arbiter_data.py > reports/val/arbiter_data_6p.txt 2>&1
say "arbiter_data (expA82) rebuilt with nospece2 -> tmp/arbiter/heads.parquet"
exit 0
