#!/usr/bin/env bash
# FRIGID offline deployment check (CPU, free): wait for the envbuild kernel, then push the internet-OFF envtest kernel,
# wait, and fetch both status files (UTF-8 mode). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
KB=rhrhrhrhrh/enveda-exp002-frigid-envbuild; KT=rhrhrhrhrh/enveda-exp002-frigid-envtest
wait_k() { for i in $(seq 1 120); do s=$(bash scripts/kg_rhrh.sh kernels status "$1" 2>&1 | tail -1); case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) echo "$s"; return 0 ;; esac; sleep 120; done; echo "timeout"; }
s=$(wait_k $KB); D=reports/val/enveda-exp002-frigid-envbuild; mkdir -p $D
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 bash scripts/kg_rhrh.sh kernels output $KB -p $D --file-pattern '(frigid_npx_status[.]json$|frigid_env_manifest[.]json$|[.]log$)' -o >/dev/null 2>&1
say "frigid envbuild $(echo "$s" | grep -o 'KernelWorkerStatus.[A-Z]*'): $(tr -d '\n ' < $D/frigid_npx_status.json 2>/dev/null | cut -c1-400)"
ok=$(.venv/Scripts/python.exe -c "import json;s=json.load(open('$D/frigid_npx_status.json'));print(int(bool(s.get('3_pack',{}).get('ok'))))" 2>/dev/null)
[ "$ok" = 1 ] || { say "frigid envtest NOT pushed: envbuild pack failed"; exit 1; }
out=$(bash scripts/kg_rhrh.sh kernels push -p EXP/EXP002/frigid/kernel_envtest 2>&1 | tail -1); say "push frigid envtest (internet OFF): $out"
case "$out" in *successfully*) ;; *) exit 2 ;; esac
s=$(wait_k $KT); D=reports/val/enveda-exp002-frigid-envtest; mkdir -p $D
PYTHONUTF8=1 PYTHONIOENCODING=utf-8 bash scripts/kg_rhrh.sh kernels output $KT -p $D --file-pattern '(frigid_npx_status[.]json$|aggregate_statistics[.]json$|[.]log$)' -o >/dev/null 2>&1
say "frigid envtest $(echo "$s" | grep -o 'KernelWorkerStatus.[A-Z]*'): $(tr -d '\n ' < $D/frigid_npx_status.json 2>/dev/null | cut -c1-500)"
exit 0
