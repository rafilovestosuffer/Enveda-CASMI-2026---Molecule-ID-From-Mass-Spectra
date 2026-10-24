#!/usr/bin/env bash
# D-2026-10-24-25: lean probes ALLR (control) / ALLRM (+ MS2DeepScore parents), Rafi CPU. Push ALLR (guarded); push ALLRM only
# after the MS2DeepScore export kernel (rafiurrahman01/enveda-exp002-ms2ds-export) is COMPLETE; smoke-check both against the
# lean-DSWAPR smoke; queue BOTH at the end of the queue, or neither (paired probes). Never submits. Supervisor-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) allr: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
push() {   # $1 = kernel dir
  if needs_push_dir kaggle "$1"; then
    for i in $(seq 1 60); do
      r=$(kaggle kernels push -p "$1" 2>&1 | tail -1)
      case "$r" in *successfully*) say "pushed $(basename "$1")"; return 0 ;; esac
      [ $((i % 6)) = 1 ] && say "push refused ($(basename "$1")): $r"
      sleep 600
    done
    return 1
  else say "restart guard: $(basename "$1") already pushed"; fi
}
push EXP/EXP002/kernels/probe_lean_allr
for i in $(seq 1 120); do
  s=$(kaggle kernels status rafiurrahman01/enveda-exp002-ms2ds-export 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "ms2ds-export failed ($s): ALLRM not pushed, nothing queued"; exit 3 ;; esac
  sleep 120
done
case "$s" in *COMPLETE*) ;; *) say "ms2ds-export not complete after 4 h: stop"; exit 3 ;; esac
mkdir -p reports/val/ms2ds-export
kaggle kernels output rafiurrahman01/enveda-exp002-ms2ds-export -p reports/val/ms2ds-export -o --file-pattern '.*\.(log|json)$' > /dev/null 2>&1
say "ms2ds-export complete: $(cat reports/val/ms2ds-export/dfp_out/ms2ds_export_info.json 2>/dev/null | tr -d '\n ' | cut -c1-260)"
push EXP/EXP002/kernels/probe_lean_allrm
ok=1
for T in allr allrm; do
  S=enveda-exp002-probe-lean-$T
  M="RERUN False|ALL r2b ranker:|ALL stash installed|LEAN_PROBE_APPLIED"
  [ "$T" = allrm ] && M="$M|MS2 parent pass installed|aligned embedding"
  SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rafiurrahman01 "$S" enveda-exp002-probe-lean-gensub-dswapr "$M" \
    "$(cat EXP/EXP002/kernels/probe_lean_$T/message.txt)" || { say "$S smoke failed"; ok=0; }
done
[ "$ok" = 1 ] || { say "a smoke failed: neither probe queued (paired)"; exit 6; }
Q=reports/submit_queue.txt
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_allr"
for T in allr allrm; do
  QL=reports/val/enveda-exp002-probe-lean-$T/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
  grep -q "^$ID|" "$Q" && { say "$ID already queued"; continue; }
  cat "$QL" >> "$Q"; say "queued enveda-exp002-probe-lean-$T (end of queue)"
done
cut -d'|' -f1 "$Q" | tee -a "$LOG"
