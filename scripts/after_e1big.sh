#!/usr/bin/env bash
# After E1-big (expA74): wait for rhrhrhrhrh/enveda-exp002-e1big, push its eval kernel, wait, download both outputs and
# run the pre-registered comparison (EXP/EXP002/harness/e1big_compare.py). Report only: never builds, queues or submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
KG="bash scripts/kg_rhrh.sh"
target=$(date -u -d 2026-10-17T00:20:00Z +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 60; done
wait_k() {
  for i in $(seq 1 160); do
    s=$($KG kernels status "$1" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) return 0 ;; *ERROR*|*CANCEL*) say "$1 FAILED: $s"; return 3 ;; esac
    sleep 300
  done
  say "$1 not complete after waiting"; return 4
}
wait_k rhrhrhrhrh/enveda-exp002-e1big || exit 3
D1=reports/val/enveda-exp002-e1big; mkdir -p "$D1"
$KG kernels output rhrhrhrhrh/enveda-exp002-e1big -p "$D1" --file-pattern '(eval[.]json|train_log[.]json|[.]log)$' -o >/dev/null 2>&1
say "e1big done: clean_guard_pass=$(python -c "import json;print(json.load(open('$D1/eval.json')).get('clean_guard_pass'))" 2>/dev/null)"
for i in 1 2 3 4 5 6; do
  out=$($KG kernels push -p EXP/EXP002/glacier_ft/kernel_big_eval 2>&1 | tail -2 | tr '\n' ' ')
  say "e1big-eval push: $out"
  case "$out" in *successfully*) break ;; esac
  sleep 900
done
wait_k rhrhrhrhrh/enveda-exp002-e1big-eval || exit 5
D2=reports/val/enveda-exp002-e1big-eval; mkdir -p "$D2"
$KG kernels output rhrhrhrhrh/enveda-exp002-e1big-eval -p "$D2" -o >/dev/null 2>&1
r=$(cd EXP/EXP002/harness && ../../../.venv/Scripts/python.exe e1big_compare.py --dir ../../../$D2 --train-log ../../../$D1 2>&1 | tail -3 | tr '\n' ' ')
say "e1big compare: $r"
exit 0
