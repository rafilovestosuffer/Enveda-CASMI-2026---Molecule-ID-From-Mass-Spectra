#!/usr/bin/env bash
# expA86: wait for the generator-parents CPU kernel (dbdrop), download its analog dump + genrecall.json + log, then run
# the offline parent-rank analysis once the local parent dump (tmp/gen_parents_npx.json) exists.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
K=rafiurrahman01/enveda-exp002-genparents-dbdrop; D=reports/val/enveda-exp002-genparents-dbdrop
for i in $(seq 1 200); do
  s=$(kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; break ;; esac
  sleep 300
done
mkdir -p "$D"
kaggle kernels output "$K" -p "$D" --file-pattern '(genparents_analogs[.]json$|genrecall.*[.]json$|[.]log$)' -o >/dev/null 2>&1
say "genparents dbdrop: analogs $( [ -s "$D/genparents_analogs.json" ] && echo yes || echo MISSING ), genrecall $( [ -s "$D/genrecall.json" ] && echo yes || echo MISSING )"
for i in $(seq 1 60); do [ -s tmp/gen_parents_npx.json ] && break; sleep 120; done
if [ -s "$D/genparents_analogs.json" ] && [ -s tmp/gen_parents_npx.json ]; then
  .venv/Scripts/python.exe EXP/EXP002/harness/gen_parent_rank.py >> "$LOG" 2>&1
  say "gen_parent_rank exit $?"
fi
exit 0
