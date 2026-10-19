#!/usr/bin/env bash
# expA84: wait for the three generator-recall CPU kernels, download genrecall.json + per-config base lists, log a summary.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for m in dbdrop lib nospec; do
  K=rafiurrahman01/enveda-exp002-genrecall-$m; D=reports/val/enveda-exp002-genrecall-$m
  for i in $(seq 1 180); do
    s=$(kaggle kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; break ;; esac
    sleep 300
  done
  mkdir -p "$D"
  kaggle kernels output "$K" -p "$D" --file-pattern '(genrecall.*[.]json$|[.]log$)' -o >/dev/null 2>&1
  if [ -s "$D/genrecall.json" ]; then
    say "genrecall $m: $(python -c "import json;d=json.load(open('$D/genrecall.json'));print([(r['cfg'],r['truth_gen'],r['truth_gen_top1'],r['gen_top1'],r['gen_top1_wrong'],r['gen_n_mean']) for r in d['results']])")"
  else
    say "genrecall $m: no genrecall.json ($s)"
  fi
done
exit 0
