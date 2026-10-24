#!/usr/bin/env bash
# D-2026-10-24-29: lean probes V0 (lab v12 generator, r2b order) / V2 (same candidates, lab v12 ranker), Rafi CPU. Push both
# (guarded), smoke-check both against the lean-ALLRM smoke, queue BOTH at the end of the queue or neither (paired probes).
# 25 Oct: v1 of both died in the generation loop (empty logs); the rebuilt kernels run each molecule in a forked worker, so the
# pushed version is > 1: the version Kaggle reports at push time is saved and written into the queue line (smoke_check writes 1).
# Never submits. Supervisor-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) v12: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
for T in v0 v2; do
  KD=EXP/EXP002/kernels/probe_lean_$T
  if needs_push_dir kaggle "$KD"; then
    for i in $(seq 1 60); do
      r=$(kaggle kernels push -p "$KD" 2>&1 | tail -1)
      case "$r" in *successfully*)
        v=$(echo "$r" | grep -o 'version [0-9]*' | grep -o '[0-9]*'); echo "$v" > tmp/chains/v12_$T.ver
        say "pushed probe_lean_$T (version $v)"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused (probe_lean_$T): $r"
      sleep 600
    done
  else say "restart guard: probe_lean_$T already pushed (version $(cat tmp/chains/v12_$T.ver 2>/dev/null))"; fi
done
ok=1
for T in v0 v2; do
  S=enveda-exp002-probe-lean-$T
  SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-probe-lean-allrm \
    "RERUN False|V r2b ranker:|aligned embedding|V tasks prepared|LEAN_PROBE_APPLIED" "$(cat EXP/EXP002/kernels/probe_lean_$T/message.txt)" \
    || { say "$S smoke failed"; ok=0; }
done
[ "$ok" = 1 ] || { say "a smoke failed: neither probe queued (paired)"; exit 6; }
for T in v0 v2; do
  QL=reports/val/enveda-exp002-probe-lean-$T/queue_line.txt; v=$(cat tmp/chains/v12_$T.ver 2>/dev/null)
  [ -n "$v" ] || { say "no saved version for $T: nothing queued"; exit 7; }
  .venv/Scripts/python.exe - "$QL" "$v" <<'PY'
import sys
p, v = sys.argv[1], sys.argv[2]
k, _old, f, m = open(p, encoding='utf-8').read().rstrip('\n').split('|', 3)
open(p, 'w', encoding='utf-8').write('|'.join([k, v, f, m]) + '\n')
PY
  grep -q "^enveda-exp002-probe-lean-$T|$v|" "$QL" || { say "queue line version fix failed for $T"; exit 8; }
done
Q=reports/submit_queue.txt
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_v12"
for T in v0 v2; do
  QL=reports/val/enveda-exp002-probe-lean-$T/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
  grep -q "^$ID|" "$Q" && { say "$ID already queued"; continue; }
  cat "$QL" >> "$Q"; say "queued enveda-exp002-probe-lean-$T version $(cut -d'|' -f2 "$QL") (end of queue)"
done
cut -d'|' -f1,2 "$Q" | tee -a "$LOG"
