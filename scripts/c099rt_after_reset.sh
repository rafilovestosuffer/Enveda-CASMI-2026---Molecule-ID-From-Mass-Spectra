#!/usr/bin/env bash
# child-099 runtime check after the 14 Nov 2026 reset (build_c099_runtime.py): push on account 4 (shahedtheboss), wait,
# download runtime_check.json + logs into reports/val/c099_runtime_check/. A measurement only: never queued or submitted.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c099rt: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
KD=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-c8d947/EXP/EXP002/kernels/c099_runtime_check
K=shahedtheboss/enveda-exp002-c099-runtime-check
W="bash scripts/kg_k4.sh"
[ -s "$KD/kernel-metadata.json" ] || { say "kernel dir missing"; exit 1; }
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611140005 ]; do sleep 300; done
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
D=reports/val/c099_runtime_check; mkdir -p "$D"
for try in 1 2 3; do
  PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 900 $W kernels output "$K" -p "$D" \
    --file-pattern '(^runtime_check[.]json$|[.]log$|^apex_extlib_audit[.]json$|^merge_report[.]json$)' -o >/dev/null 2>&1
  [ -s "$D/runtime_check.json" ] && break
  sleep 120
done
[ -s "$D/runtime_check.json" ] && say "runtime: $(head -c 300 "$D/runtime_check.json" | tr '\n' ' ')" || say "no runtime_check.json"
