#!/usr/bin/env bash
# 24 Oct (23 Oct 22:50 UTC): every PENDING Enveda chain after the session restart that killed all app-launched
# processes. Replaces chains_up.sh (which still lists the superseded c063_after.sh and finished waiters). Launched from
# Windows Task Scheduler (task "EnvedaChains", one-time) so a Claude Code session change cannot kill it.
# Never run two copies: check `ps -ef | grep "scripts/"` first. Each entry is idempotent from its current state:
#   c060 / c062 / c064 / c066 / c065 / c063b-fallback  24 Oct reset slate (waits for 00:02 UTC / c060b's queue line)
#   day1024 / day1025                                   day readers (after_submit_day.sh, CLI-warning fix D-2026-10-24-04)
#   c067 / c068v2 / c069v2 / c070                       gated 25-26 Oct children (k4 steps of c068 / c069 already done)
#   dswapr / leannet-v2                                 probes queued after 24 Oct 12:00 UTC
#   r2fg / ens4 / r3h / v7lab / r3he                    TPU seeds, ensemble, hard-negative recipe readers
# Done and NOT relaunched: k4_timing, k4_smoke_c063b, k4 forced dry run, netlab_wait, ens_wait, wait_r2c/d/e, day1023.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
run() { n=$1; shift; nohup "$@" > "tmp/chains/$n.log" 2>&1 & echo "$(date -u +%FT%TZ) chains_up2: $n pid $!" >> reports/post_reset_push.log; }
run c060 bash scripts/c060_after_reset.sh
run c062 bash scripts/c062_after.sh
run c064 bash scripts/c064_after.sh
run c066 bash scripts/c066_after.sh
run c065 bash scripts/c065_after.sh
run c063b bash scripts/c063b_fallback.sh
run day1024 bash scripts/after_submit_day.sh 2026-10-24 read_1024
run day1025 bash scripts/after_submit_day.sh 2026-10-25 read_1025
run c067 bash scripts/c067_after.sh
run c068v2 bash scripts/c068_after_v2.sh
run c069v2 bash scripts/c069_after_v2.sh
run c070 bash scripts/c070_after.sh
run dswapr bash scripts/dswapr_after.sh
run leannet2 bash scripts/leannet_after_v2.sh
run r2fg bash scripts/r2fg_wait.sh
run ens4 bash scripts/ens4_after_r2fg.sh
run r3h bash scripts/r3h_wait.sh
run v7lab bash scripts/v7lab_after_r3h.sh
run r3he bash scripts/r3he_chain.sh
wait
