#!/usr/bin/env bash
# expA97 GPU pilot: only after the CPU debug kernel's frigid_npx_status.json shows 3_dataset ok AND 4_bench ok, push the
# GPU kernel EXP/EXP002/frigid/kernel_npx (MAX_SPECTRA 120, true formula, upper-bound protocol) on rhrh, retry while the
# 2 GPU slots are busy, then wait + download with scripts/frigid_npx_wait.sh (UTF-8 mode). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
S=reports/val/enveda-exp002-frigid-npx-cpu/frigid_npx_status.json
ok=$(.venv/Scripts/python.exe -c "import json;s=json.load(open('$S'));print(int(bool(s.get('3_dataset',{}).get('ok')) and bool(s.get('4_bench',{}).get('ok'))))" 2>/dev/null)
[ "$ok" = 1 ] || { say "frigid GPU pilot NOT pushed: CPU debug status not ok ($(tr -d '\n ' < "$S" 2>/dev/null | cut -c1-200))"; exit 1; }
v=""
for i in $(seq 1 36); do
  out=$(bash scripts/kg_rhrh.sh kernels push -p EXP/EXP002/frigid/kernel_npx 2>&1 | tail -2 | tr '\n' ' ')
  say "push frigid npx GPU pilot (rhrh, 60 spectra x 30 attempts): $out"
  case "$out" in *successfully*) v=1; break ;; esac
  sleep 600
done
[ -n "$v" ] || exit 2
bash scripts/frigid_npx_wait.sh
exit 0
