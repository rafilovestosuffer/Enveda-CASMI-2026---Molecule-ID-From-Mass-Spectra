#!/usr/bin/env bash
# Chain wrapper (24 Oct 2026, D-2026-10-24-13): runs one chain script and writes tmp/chains/<name>.done when it exits (any
# exit code). A chain killed from outside (console close, session restart, reboot) leaves no .done, so
# scripts/watchdog.sh starts it again; every push step in the chains is behind lib_restart.sh's guard.
#   bash scripts/run_chain.sh <name> <script> [args...]     (one Task Scheduler task EnvedaCh_<name> per chain)
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:/mingw64/bin:$PATH"
n=$1; shift
mkdir -p tmp/chains
[ -e "tmp/chains/$n.done" ] && exit 0
echo "$(date -u +%FT%TZ) chain $n started: $*" >> reports/post_reset_push.log
bash "$@" >> "tmp/chains/$n.log" 2>&1
rc=$?
echo "$(date -u +%FT%TZ) rc=$rc" > "tmp/chains/$n.done"
echo "$(date -u +%FT%TZ) chain $n finished rc=$rc" >> reports/post_reset_push.log
