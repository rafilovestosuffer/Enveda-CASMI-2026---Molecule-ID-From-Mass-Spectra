#!/usr/bin/env bash
# 22 Oct 09:40 UTC (D-2026-10-22-10): the five post-reset child chains on the child-060b base, started detached.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
run() { n=$1; shift; nohup "$@" > "tmp/chains/$n.log" 2>&1 & echo "$(date -u +%FT%TZ) chains_b: $n pid $!" >> reports/post_reset_push.log; }
run c060 bash scripts/c060_after_reset.sh
run c062 bash scripts/c062_after.sh
run c063 bash scripts/c063_after.sh
run c064 bash scripts/c064_after.sh
run c066 bash scripts/c066_after.sh
wait
