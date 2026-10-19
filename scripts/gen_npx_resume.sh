#!/usr/bin/env bash
# Resume of gen_npx_chain.sh + after_nospece2_genD.sh (17 Oct ~06:35 UTC): the genD dbdrop dump is already fetched; wait
# for the Rafi lib-genD and nospece2-genD runs, download ONLY the gate files (npx/, npx_summary/, logs, submissions:
# the full outputs carry ~1.3 GB of work dirs each, mobile data), then run the pre-registered expA90 study
# (harness/gen_cfg_study.py genD; exact nospece2 clause) and the pre-registered expA98 arbiter study on the D dumps for
# both bases (child-032 lineage default, child-033 lineage ARB_BASE_VARIANT=c027r). Report only; never queues.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
PAT="(npx/|npx_summary/|[.]log$|submission)"   # unanchored: the CLI matches a longer path, ^npx/ never matched (17 Oct)
for k in npx-lib-genD npx-nospece2-ccby-genD; do
  K=rafiurrahman01/enveda-exp002-$k; D=reports/val/enveda-exp002-$k
  for i in $(seq 1 170); do
    s=$(kaggle kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "gen-npx $K FAILED: $s"; break ;; esac
    sleep 300
  done
  mkdir -p "$D"
  kaggle kernels output "$K" -p "$D" --file-pattern "$PAT" -o >/dev/null 2>&1
  for f in fuse.py gl_fuse.py; do
    [ -s "$D/npx/fwd/$f" ] || { mkdir -p "$D/npx/fwd"; cp "reports/val/enveda-exp002-npx-dbdrop-full/npx/fwd/$f" "$D/npx/fwd/$f"; }
  done
  say "gen-npx fetched $K (gate files): stage_cache $( [ -s "$D/npx/stage_cache/base.json" ] && echo yes || echo MISSING )"
done
.venv/Scripts/python.exe EXP/EXP002/harness/gen_cfg_study.py genD > reports/val/gen_cfg_study_genD.out 2>&1
say "gen-npx: gen_cfg_study genD exit $? -> reports/val/gen_cfg_study_genD.json (report only)"
.venv/Scripts/python.exe EXP/EXP002/harness/arbiter_study.py --tag genD > reports/val/arbiter_study_genD.out 2>&1
say "arbiter_study --tag genD (c028 base) exit $?"
ARB_BASE_VARIANT=c027r .venv/Scripts/python.exe EXP/EXP002/harness/arbiter_study.py --tag genD > reports/val/arbiter_study_genD_c027r.out 2>&1
say "arbiter_study --tag genD (c027r base) exit $?"
exit 0
