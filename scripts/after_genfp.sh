#!/usr/bin/env bash
# expA88: wait for the fingerprint-parent CPU kernel (dbdrop), download genparents_fp.json + log, rerun the offline
# parent-rank analysis (harness/gen_parent_rank.py also reads the expA86 analog dump when it is there).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
K=rafiurrahman01/enveda-exp002-genfp-dbdrop; D=reports/val/enveda-exp002-genfp-dbdrop
for i in $(seq 1 150); do
  s=$(kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; break ;; esac
  sleep 300
done
mkdir -p "$D"
kaggle kernels output "$K" -p "$D" --file-pattern '(genparents_fp[.]json$|[.]log$)' -o >/dev/null 2>&1
say "genfp dbdrop: fp dump $( [ -s "$D/genparents_fp.json" ] && echo yes || echo MISSING )"
if [ -s "$D/genparents_fp.json" ] && [ -s tmp/gen_parents_npx.json ]; then
  .venv/Scripts/python.exe EXP/EXP002/harness/gen_parent_rank.py >> "$LOG" 2>&1
  say "gen_parent_rank (with fp) exit $?"
fi
exit 0
