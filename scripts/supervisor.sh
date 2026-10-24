#!/usr/bin/env bash
# Chain supervisor (24 Oct 2026, D-2026-10-24-13 amended): replaces Task Scheduler launches, which on this laptop start
# processes minutes late or kill them (0xC000013A). One instance at a time (heartbeat tmp/chains/supervisor.beat younger
# than 5 min = another supervisor is alive -> exit). Every 2 min: each chain in tmp/chains/managed.txt without a .done and
# without a live PID (tmp/chains/<name>.pid) is started as `bash scripts/run_chain.sh <name> <script args>` (nohup). Chains
# are restart-safe (push guards, state checks). Started from a Claude session (background) or by the backup task.
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:/mingw64/bin:$PATH"
B=tmp/chains/supervisor.beat; LOG=reports/post_reset_push.log
if [ -e "$B" ] && [ $(( $(date +%s) - $(stat -c %Y "$B") )) -lt 300 ] && [ "$(cat "$B" 2>/dev/null)" != "$$" ]; then
  echo "$(date -u +%FT%TZ) supervisor: another instance is alive (pid $(cat "$B")), exiting" >> "$LOG"; exit 0
fi
echo $$ > "$B"; echo "$(date -u +%FT%TZ) supervisor: started (pid $$)" >> "$LOG"
while true; do
  [ "$(cat "$B" 2>/dev/null)" = "$$" ] || { echo "$(date -u +%FT%TZ) supervisor $$: heartbeat taken over, exiting" >> "$LOG"; exit 0; }
  touch "$B"
  while IFS='|' read -r n cmd; do
    n=$(echo "$n" | tr -d '\r'); cmd=$(echo "$cmd" | tr -d '\r')
    [ -z "$n" ] && continue
    [ -e "tmp/chains/$n.done" ] && continue
    p=$(cat "tmp/chains/$n.pid" 2>/dev/null)
    if [ -n "$p" ] && kill -0 "$p" 2>/dev/null; then continue; fi
    nohup bash scripts/run_chain.sh "$n" $cmd > /dev/null 2>&1 &
    echo $! > "tmp/chains/$n.pid"
    echo "$(date -u +%FT%TZ) supervisor: started $n (pid $!)" >> "$LOG"
    sleep 2
  done < tmp/chains/managed.txt
  sleep 120
done
