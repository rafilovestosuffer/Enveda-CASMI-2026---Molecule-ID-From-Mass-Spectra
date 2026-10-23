#!/usr/bin/env bash
# D-2026-10-22-11 tail, 23 Oct: child-063b r3 / r2 dry runs were pushed on k4 by hand at 06:2x UTC (the c060b k4 dry run
# smoked OK at 06:18 UTC). This waits for both and smoke-checks them against the c060b k4 dry run. Never queues, never
# submits (smoke_check.sh writes dryrun_ok.txt for the k4 owner). Launch detached like chains_up.sh.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) k4dry: $*" | tee -a "$LOG"; }
for r in 3 2; do
  SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh shahedtheboss enveda-exp002-c063b-c3sr$r-k4 enveda-exp002-c060b-k4 \
    "RERUN False|SWAP generator: library|C3_INSERT_APPLIED|N1_CHALLENGER_FINAL" "k4 dry run of child-063b r$r" \
    || say "c063b r$r k4 dry run failed"
done
