#!/usr/bin/env bash
# D-2026-10-22-11: k4 (shahedtheboss) GPU dry runs of the 24 Oct slate. Kaggle refuses competition data until the k4
# account accepts the rules (Rafi must click that), so retry every 15 min. Order: c060b (base), then c063b r3 and r2
# (D2-ranked class-3 insert; fallback if c064b fails). Never queues, never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) k4dry: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
push() {
  for i in $(seq 1 400); do
    o=$(bash scripts/kg_k4.sh kernels push -p "$1" 2>&1 | tail -1)
    case "$o" in *successfully*) say "pushed $1"; return 0 ;; esac
    [ $((i % 8)) = 1 ] && say "push refused ($1): $o"
    sleep 900
  done
  return 1
}
push tmp/k4_c060b || exit 2
push tmp/k4_c063b_r3 || exit 2
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh shahedtheboss enveda-exp002-c060b-k4 enveda-exp002-c053-c027-pcl \
  "RERUN False|PubChem ensemble rule|N1_CHALLENGER_FINAL|E004_PREFLIGHT|ANALOGUE_PARENTS active=6" "k4 dry run of child-060b" \
  || say "c060b k4 dry run failed"
push tmp/k4_c063b_r2 || exit 2
for r in 3 2; do
  SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh shahedtheboss enveda-exp002-c063b-c3sr$r-k4 enveda-exp002-c060b-k4 \
    "RERUN False|SWAP generator: library|C3_INSERT_APPLIED|N1_CHALLENGER_FINAL" "k4 dry run of child-063b r$r" \
    || say "c063b r$r k4 dry run failed"
done
