#!/usr/bin/env bash
# expA89: wait for the three fingerprint-parent generator CPU kernels, download genrecall.json + logs (+ base lists),
# then run the pre-registered harness/genfp_gate.py (F/G replace B only if it passes).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for m in dbdrop lib nospec; do
  K=rafiurrahman01/enveda-exp002-genfpgen-$m; D=reports/val/enveda-exp002-genfpgen-$m
  for i in $(seq 1 170); do
    s=$(kaggle kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; break ;; esac
    sleep 300
  done
  mkdir -p "$D"
  kaggle kernels output "$K" -p "$D" --file-pattern '(genrecall.*[.]json$|[.]log$)' -o >/dev/null 2>&1
  say "genfpgen $m: $( [ -s "$D/genrecall.json" ] && .venv/Scripts/python.exe -c "import json;d=json.load(open('$D/genrecall.json'));print([(r['cfg'],r['truth_gen'],r['truth_gen_top1'],r['gen_top1'],r['gen_top1_wrong'],r['seconds']) for r in d['results']])" || echo 'no genrecall.json')"
done
if [ -s reports/val/enveda-exp002-genfpgen-dbdrop/genrecall.json ] && [ -s reports/val/enveda-exp002-genfpgen-lib/genrecall.json ] && [ -s reports/val/enveda-exp002-genfpgen-nospec/genrecall.json ]; then
  .venv/Scripts/python.exe EXP/EXP002/harness/genfp_gate.py > reports/val/genfp_gate.out 2>&1
  say "genfp_gate exit $? choice $(.venv/Scripts/python.exe -c "import json;print(json.load(open('reports/val/genfp_gate.json'))['choice'])" 2>/dev/null)"
fi
exit 0
