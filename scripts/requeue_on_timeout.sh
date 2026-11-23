#!/usr/bin/env bash
# Re-arm commit chains that gave up while their kernel was still QUEUED on Kaggle (23 Nov 2026).
# dual_chain.sh / genchild_chain.sh wait 10 h for COMPLETE, then exit 3 ("not complete: NOT queued"). On 23 Nov both
# child-112 (rhrh) and child-113 (account 1) sat in Kaggle's GPU queue for 3+ h. When a listed chain's .done shows rc=3
# and its log ends with "NOT queued" after a QUEUED / RUNNING status line, this script removes the .done so scripts/supervisor.sh starts the chain again; the
# chains are restart-safe (an existing kernel version is not pushed again, they go straight to waiting). At most MAXR
# re-arms per chain. Exits when every listed chain is done with rc != 3 or out of re-arms, or after 40 h. Never submits.
#   bash scripts/requeue_on_timeout.sh <chain> [<chain> ...]
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
MAXR=2
say() { echo "$(date -u +%FT%TZ) requeue: $*" | tee -a "$LOG"; }
declare -A tries
for c in "$@"; do tries[$c]=0; done
end=$(( $(date +%s) + 40 * 3600 ))
while [ "$(date +%s)" -lt "$end" ]; do
  open=0
  for c in "$@"; do
    d=tmp/chains/$c.done
    if [ ! -e "$d" ]; then open=1; continue; fi
    grep -q "rc=3" "$d" || continue
    tail -3 "tmp/chains/$c.log" 2>/dev/null | grep -q "NOT queued" || continue
    # only a timeout (kernel still QUEUED / RUNNING); an ERROR or CANCEL kernel must not be re-armed (it would be re-pushed)
    tail -3 "tmp/chains/$c.log" 2>/dev/null | grep "status v" | grep -qE "QUEUED|RUNNING" || continue
    if [ "${tries[$c]}" -ge "$MAXR" ]; then continue; fi
    tries[$c]=$(( ${tries[$c]} + 1 ))
    mv "$d" "$d.timeout${tries[$c]}"
    say "$c gave up while its kernel was not complete: re-armed (${tries[$c]}/$MAXR)"
    open=1
  done
  [ "$open" = 0 ] && { say "all chains settled: $*"; exit 0; }
  sleep 300
done
say "40 h passed: stopping ($*)"
