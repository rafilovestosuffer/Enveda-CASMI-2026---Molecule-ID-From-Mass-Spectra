#!/usr/bin/env bash
# Config D cost side (expA86 kernels on lib / nospec): wait, download genrecall.json + log for harness/gen_select.py.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for m in lib nospec; do
  K=rafiurrahman01/enveda-exp002-genparents-$m; D=reports/val/enveda-exp002-genparents-$m
  for i in $(seq 1 120); do
    s=$(kaggle kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; break ;; esac
    sleep 300
  done
  mkdir -p "$D"
  kaggle kernels output "$K" -p "$D" --file-pattern '(genrecall.*[.]json$|genparents_analogs[.]json$|[.]log$)' -o >/dev/null 2>&1
  say "genparents $m: $( [ -s "$D/genrecall.json" ] && .venv/Scripts/python.exe -c "import json;d=json.load(open('$D/genrecall.json'));print([(r['cfg'],r['truth_base'],r['gen_top1'],r['gen_top1_wrong'],r['gen_n_mean'],r['seconds']) for r in d['results']])" || echo 'no genrecall.json')"
done
.venv/Scripts/python.exe EXP/EXP002/harness/gen_select.py > reports/val/gen_select.out 2>&1
say "gen_select (after D cost side): $(.venv/Scripts/python.exe -c "import json;d=json.load(open('reports/val/gen_select.json'));print(d['choice'], d['gpu_tag'], d['ranking'])" 2>/dev/null)"
exit 0
