#!/usr/bin/env bash
# Account-1 priority pusher (22 Nov 2026; replaces fastpush_acct1_g1t.sh). g-route kernels must run on rafiurrahman01
# (the generated-structure index is that account's private kernel output). Every 90 s it reads tmp/chains/acct1_order.txt
# (one kernel dir name per line, under this worktree's EXP/EXP002/kernels, in priority order; '#' lines ignored) and pushes
# the first kernel that lib_restart.sh's guard says has no running / queued / complete version: one attempt per round.
# Kernels can be appended to the file while it runs. child-108 is NOT pushed here (scripts/c108b_chain.sh owns it on both
# team accounts). Never queues or submits. Stops after 72 h.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) acct1push: $*" | tee -a "$LOG"; }
K=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-gpu-e2871b/EXP/EXP002/kernels
OF=tmp/chains/acct1_order.txt
end=$(( $(date +%s) + 72 * 3600 )); n=0; missing=" "
say "started; order file $OF"
while [ "$(date +%s)" -lt "$end" ]; do
  pending=""
  for d in $(tr -d '\r' < "$OF" 2>/dev/null); do
    case "$d" in \#*|"") continue ;; esac
    case "$d" in *c108*) continue ;; esac
    if [ ! -s "$K/$d/kernel-metadata.json" ]; then
      case "$missing" in *" $d "*) ;; *) say "missing $K/$d (skipped)"; missing="$missing$d " ;; esac
      continue
    fi
    needs_push_dir kaggle "$K/$d" || continue
    pending=$d; break
  done
  if [ -n "$pending" ]; then
    r=$(timeout 600 kaggle kernels push -p "$K/$pending" 2>&1 | grep -v outdated | tail -1)
    case "$r" in
      *successfully*) say "pushed $pending: $r" ;;
      *"session count"*) n=$((n + 1)); [ $((n % 20)) = 1 ] && say "$pending refused (attempt $n): GPU session limit" ;;
      *) say "$pending push error: $r" ;;
    esac
    sleep 90
  else
    sleep 300
  fi
done
say "72 h reached; exiting"
