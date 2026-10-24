#!/usr/bin/env bash
# Watchdog (24 Oct 2026, D-2026-10-24-13), Task Scheduler EnvedaWatchdog every 10 min: for each chain in
# tmp/chains/managed.txt ("name|script args") without tmp/chains/<name>.done, (re)create its one-time task EnvedaCh_<name>
# if missing and run it. Task Scheduler ignores a run request while that task's instance is still running, so a live
# chain is never doubled; a killed one restarts within 10 min. Remove a line from managed.txt to retire a chain.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
B='C:\Users\Rafi\Desktop\Git\usr\bin\bash.exe'
while IFS='|' read -r n cmd; do
  [ -z "$n" ] && continue
  [ -e "tmp/chains/$n.done" ] && continue
  t="EnvedaCh_$n"
  if ! schtasks //query //tn "$t" >/dev/null 2>&1; then
    schtasks //create //tn "$t" //tr "$B -l C:/Users/Rafi/Desktop/ENVEDA-CASMI/scripts/run_chain.sh $n $cmd" //sc once //sd 01/01/2026 //st 00:00 //f >/dev/null 2>&1
  fi
  st=$(schtasks //query //tn "$t" //fo csv //nh 2>/dev/null | tr -d '"' | cut -d, -f3)
  case "$st" in
    *Running*) ;;
    *) schtasks //run //tn "$t" >/dev/null 2>&1 && echo "$(date -u +%FT%TZ) watchdog: started $n (task $t, was ${st:-unknown})" >> reports/post_reset_push.log ;;
  esac
done < tmp/chains/managed.txt
