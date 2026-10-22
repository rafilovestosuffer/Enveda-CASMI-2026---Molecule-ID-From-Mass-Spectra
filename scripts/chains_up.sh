#!/usr/bin/env bash
# Start every PENDING Enveda chain detached (updated 22 Oct 09:15 UTC after a laptop reboot). Launch through PowerShell
# so a Claude Code session change cannot kill them:
#   powershell -Command "Start-Process -WindowStyle Hidden 'C:\Users\Rafi\Desktop\Git\usr\bin\bash.exe' -ArgumentList '-l','C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/chains_up.sh'"
# Each entry is idempotent (waits / checks before pushing). Never run two copies: check `ps -ef | grep "bash scripts/"`.
# Done and removed: after_submit_1022, c059b (dropped D-2026-10-22-09), pcwin-r2b, pcdeep-fp, v5lab, v6lab, ev-r2b-cpu,
# cuda-test2.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
mkdir -p tmp/chains
run() { n=$1; shift; nohup "$@" > "tmp/chains/$n.log" 2>&1 & echo "$(date -u +%FT%TZ) chains_up: $n pid $!" >> reports/post_reset_push.log; }
run c060 bash scripts/c060_after_reset.sh
run c062 bash scripts/c062_after.sh
run c063 bash scripts/c063_after.sh
run c064 bash scripts/c064_after.sh
run c066 bash scripts/c066_after.sh
run c065 bash scripts/c065_after.sh
run day1023 bash scripts/after_submit_day.sh 2026-10-23 read_1023
run day1024 bash scripts/after_submit_day.sh 2026-10-24 read_1024
run day1025 bash scripts/after_submit_day.sh 2026-10-25 read_1025
run wait_r2c bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-v2-r2c reports/val/dfp-v2-r2c
run wait_r2d bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-dfp-v2-r2d reports/val/dfp-v2-r2d rhrh
run wait_r2e bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-dfp-v2-r2e reports/val/dfp-v2-r2e k4
wait
