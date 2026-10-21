#!/usr/bin/env bash
# Start every pending Enveda chain detached (22 Oct 2026). Launch through PowerShell so a Claude Code session change
# cannot kill them:
#   powershell -Command "Start-Process -WindowStyle Hidden 'C:\Users\Rafi\Desktop\Git\usr\bin\bash.exe' -ArgumentList '-l','C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/chains_up.sh'"
# Each entry is idempotent (waits / checks before pushing). Never run two copies: check `ps -ef | grep "bash scripts/"`.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
run() { n=$1; shift; nohup "$@" > "tmp/chains/$n.log" 2>&1 & echo "$(date -u +%FT%TZ) chains_up: $n pid $!" >> reports/post_reset_push.log; }
run after_submit_1022 bash scripts/after_submit_1022.sh
run c059b bash scripts/c059b_after_reset.sh
run wait_pcwin_r2b bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-pcwin-r2b reports/val/dfp-pcwin-r2b
run c060 bash scripts/c060_after_reset.sh
run c062 bash scripts/c062_after.sh
run c063 bash scripts/c063_after.sh
run c064 bash scripts/c064_after.sh
run pcdeep_fp bash scripts/pcdeep_fp_finish.sh
run v5lab env V5_PUSH=2 bash scripts/v5lab_chain.sh
run day1023 bash scripts/after_submit_day.sh 2026-10-23 read_1023
run day1024 bash scripts/after_submit_day.sh 2026-10-24 read_1024
run day1025 bash scripts/after_submit_day.sh 2026-10-25 read_1025
run wait_r2c bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-v2-r2c reports/val/dfp-v2-r2c
run wait_r2d bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-dfp-v2-r2d reports/val/dfp-v2-r2d rhrh
run wait_ev bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-ev-r2b-cpu reports/val/dfp-ev-r2b-cpu
wait
