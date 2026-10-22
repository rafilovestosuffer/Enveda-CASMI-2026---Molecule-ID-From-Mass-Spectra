#!/usr/bin/env bash
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
nohup bash scripts/v6lab_chain.sh > tmp/chains/v6lab.log 2>&1 &
echo "$(date -u +%FT%TZ) chains: v6lab pid $!" >> reports/post_reset_push.log
wait
