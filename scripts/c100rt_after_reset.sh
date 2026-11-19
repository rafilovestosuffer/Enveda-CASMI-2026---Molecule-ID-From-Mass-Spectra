#!/usr/bin/env bash
# child-100 runtime/coverage check (D-2026-11-19-03) after the 21 Nov 2026 00:00 UTC GPU reset on account 2 (rhrhrhrhrh).
# Full scoring path forced on the 400 visible molecules (EXP/EXP002/kernels/build_c100_runtime.py); never queued or submitted.
# Downloads runtime_check.json + logs to reports/val/c100_runtime_check/. Restart-safe (lib_restart.sh guard).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c100rt: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/keep-working-ac73f5
KD=$WT/EXP/EXP002/kernels/c100_runtime_check
K=rhrhrhrhrh/enveda-exp002-c100-runtime-check
W="bash scripts/kg_rhrh.sh"
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611210005 ]; do sleep 300; done
if needs_push_dir $W "$KD"; then
  ok=""
  for i in $(seq 1 48); do
    r=$(timeout 600 $W kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1)
    case "$r" in *successfully*) say "pushed: $r"; ok=1; break ;; esac
    [ $((i % 4)) = 1 ] && say "push refused ($i): $r"
    sleep 900
  done
  [ -n "$ok" ] || { say "push failed after 12 h"; exit 2; }
fi
s=""
for i in $(seq 1 720); do
  s=$(timeout 120 $W kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
  sleep 60
done
say "$K status: $s"
D=reports/val/c100_runtime_check; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 1800 $W kernels output "$K" -p "$D" --file-pattern '(runtime_check[.]json|[.]log$|_report[.]json|_audit[.]json)' -o >/dev/null 2>&1
  [ -s "$D/runtime_check.json" ] && break
  sleep 120
done
[ -s "$D/runtime_check.json" ] && say "runtime: $(head -c 300 "$D/runtime_check.json" | tr '\n' ' ')" || say "no runtime_check.json"
