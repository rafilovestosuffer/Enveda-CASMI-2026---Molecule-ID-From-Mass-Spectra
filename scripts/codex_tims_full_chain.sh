#!/usr/bin/env bash
# Codex's timsTOF class-3 confirmation, full matched pair (reports/CODEX_TO_CLAUDE_2026-10-17.md): baseline A and
# generator config D on the same 250-identity contract, both on Rafi's GPU (two concurrent sessions). Pushed only after
# the 10-query smoke passed every listed check (17 Oct 20:40 UTC, see HANDOFF). Packages are NOT modified. Fetches only
# npx/ and npx_summary/ and runs Codex's pre-registered evaluator. Never submits, never queues.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
A=rafiurrahman01/enveda-exp002-codex-class3-tims-full
D=rafiurrahman01/enveda-exp002-codex-class3-tims-full-gend
push() {  # $1 package folder
  for i in $(seq 1 12); do
    out=$(kaggle kernels push -p "$1" 2>&1 | tail -2 | tr '\n' ' ')
    say "push $1: $out"
    case "$out" in *successfully*) return 0 ;; esac
    sleep 600
  done
  return 1
}
push EXP/EXP002/kernels/codex_class3_tims_full || { say "tims full A push failed"; exit 2; }
push EXP/EXP002/kernels/codex_class3_tims_full_gend || { say "tims full D push failed"; exit 2; }
done_a=""; done_d=""
for i in $(seq 1 200); do
  sa=$(kaggle kernels status "$A" 2>&1 | tail -1); sd=$(kaggle kernels status "$D" 2>&1 | tail -1)
  case "$sa" in *COMPLETE*|*ERROR*|*CANCEL*) done_a=1 ;; esac
  case "$sd" in *COMPLETE*|*ERROR*|*CANCEL*) done_d=1 ;; esac
  [ -n "$done_a" ] && [ -n "$done_d" ] && break
  sleep 300
done
say "tims full A: $(echo "$sa" | grep -o 'KernelWorkerStatus.[A-Z]*') | D: $(echo "$sd" | grep -o 'KernelWorkerStatus.[A-Z]*')"
for k in "$A" "$D"; do
  out=reports/val/${k#*/}; mkdir -p "$out"
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 kaggle kernels output "$k" -p "$out" --file-pattern '^(npx/|npx_summary/)' --page-size 200 -o >/dev/null 2>&1
  say "fetched $k: $(cat "$out/npx_summary/channel_health.json" 2>/dev/null | tr -d '\n ' | grep -o '"healthy":[a-z]*' | head -1)"
done
.venv/Scripts/python.exe EXP/EXP002/harness/codex_tims_confirm.py --reference enveda-exp002-codex-class3-tims-full \
  --panel enveda-exp002-codex-class3-tims-full-gend > reports/val/codex_tims_confirm.out 2>&1
say "codex_tims_confirm exit $?: $(tail -c 600 reports/val/codex_tims_confirm.out | tr '\n' ' ')"
exit 0
