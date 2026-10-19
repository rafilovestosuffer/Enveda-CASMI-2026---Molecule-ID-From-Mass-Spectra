#!/usr/bin/env bash
# expA95: wait for the D-plus-fingerprint CPU kernels (dbdrop on rafiurrahman01, lib / nospec on rhrhrhrhrh: the
# primary account was at its 5 CPU sessions), download genrecall.json + logs, run harness/genh_gate.py (report only).
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
cli() { if [ "$1" = rhrh ]; then shift; bash scripts/kg_rhrh.sh "$@"; else shift; kaggle "$@"; fi; }
for pair in "rafi:rafiurrahman01:dbdrop" "rhrh:rhrhrhrhrh:lib" "rhrh:rhrhrhrhrh:nospec"; do
  acc=${pair%%:*}; rest=${pair#*:}; own=${rest%%:*}; m=${rest#*:}
  K=$own/enveda-exp002-genfpgend-$m; D=reports/val/enveda-exp002-genfpgend-$m
  for i in $(seq 1 170); do
    s=$(cli "$acc" kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; break ;; esac
    sleep 300
  done
  mkdir -p "$D"
  cli "$acc" kernels output "$K" -p "$D" --file-pattern '(genrecall.*[.]json$|[.]log$)' -o >/dev/null 2>&1
  say "genfpgend $m: $( [ -s "$D/genrecall.json" ] && .venv/Scripts/python.exe -c "import json;d=json.load(open('$D/genrecall.json'));print([(r['cfg'],r['truth_gen'],r['truth_gen_top1'],r['gen_top1'],r['gen_top1_wrong'],r['seconds']) for r in d['results']])" || echo 'no genrecall.json')"
done
.venv/Scripts/python.exe EXP/EXP002/harness/genh_gate.py > reports/val/genh_gate.out 2>&1
say "genh_gate exit $? pass $(.venv/Scripts/python.exe -c "import json;print(json.load(open('reports/val/genh_gate.json'))['verdict'].get('pass_'))" 2>/dev/null)"
exit 0
