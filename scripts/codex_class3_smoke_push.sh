#!/usr/bin/env bash
# Run Codex's prepared class-3 HOLD-244 SMOKE package (EXP/EXP002/kernels/codex_class3_hold_smoke, BUILT_NOT_PUSHED; its
# preregistration: run only on a free GPU slot without displacing armed jobs) as soon as Rafi's second slot frees
# (the nospece2-genD run completes). Package files are NOT modified. Download the output for Codex's validation
# (harness/class3_validation.py); the full A / gen<X> runs stay with Codex's checks. Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 170); do
  s=$(kaggle kernels status rafiurrahman01/enveda-exp002-npx-nospece2-ccby-genD 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 300
done
K=rafiurrahman01/enveda-exp002-codex-class3-hold-smoke; v=""
for i in $(seq 1 18); do
  out=$(kaggle kernels push -p EXP/EXP002/kernels/codex_class3_hold_smoke 2>&1 | tail -2 | tr '\n' ' ')
  say "push codex class3 smoke: $out"
  case "$out" in *successfully*) v=1; break ;; esac
  sleep 600
done
[ -n "$v" ] || { say "codex class3 smoke push failed"; exit 2; }
for i in $(seq 1 120); do
  s=$(kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "codex class3 smoke FAILED: $s"; break ;; esac
  sleep 300
done
D=reports/val/enveda-exp002-codex-class3-hold-smoke; mkdir -p "$D"
kaggle kernels output "$K" -p "$D" -o >/dev/null 2>&1
say "codex class3 smoke fetched: $(ls "$D" | head -12 | tr '\n' ' ')"
exit 0
