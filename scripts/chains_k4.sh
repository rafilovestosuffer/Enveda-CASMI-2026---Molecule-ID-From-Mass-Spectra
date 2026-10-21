#!/usr/bin/env bash
# k 4 (shahedtheboss) waiters, started detached like chains_up.sh.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
run() { n=$1; shift; nohup "$@" > "tmp/chains/$n.log" 2>&1 & echo "$(date -u +%FT%TZ) chains_k4: $n pid $!" >> reports/post_reset_push.log; }
run wait_r2e bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-dfp-v2-r2e reports/val/dfp-v2-r2e k4
run wait_cudatest2 bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-dfp-cuda-test2 reports/val/dfp-cuda-test2 k4
wait
