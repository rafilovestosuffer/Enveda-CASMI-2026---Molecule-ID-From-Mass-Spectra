#!/usr/bin/env bash
# expA102: after gen_npx_resume.sh has fetched nospece2-genD and written gen_cfg_study_genD.json, run the pre-registered
# config-D study on the deployed child-027 base (harness/gen_cfg_c027_study.py genD). Report only; never queues.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 200); do
  [ -s reports/val/gen_cfg_study_genD.json ] && [ -s reports/val/enveda-exp002-npx-nospece2-ccby-genD/npx/stage_cache/base.json ] && break
  sleep 300
done
[ -s reports/val/enveda-exp002-npx-nospece2-ccby-genD/npx/stage_cache/base.json ] || { say "expA102: nospece2-genD dump missing; not run"; exit 1; }
.venv/Scripts/python.exe EXP/EXP002/harness/gen_cfg_c027_study.py genD > reports/val/gen_cfg_c027_study_genD.out 2>&1
rc=$?
say "expA102 gen_cfg_c027_study genD exit $rc: $(tr -d '\n ' < reports/val/gen_cfg_c027_study_genD.out | grep -o '"c027r":{[^}]*}' | head -1)"
exit 0
