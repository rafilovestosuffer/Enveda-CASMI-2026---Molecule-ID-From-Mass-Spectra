#!/usr/bin/env bash
# One-shot: after the weekly GPU reset, push the planned kernels on both team accounts, then wait for the rhrh commit
# smoke of a submission child, check its log markers and queue it behind a named entry of reports/submit_queue.txt.
# usage: scripts/post_reset_push.sh RESET_UTC RAFI_DIR RHRH_DIR RHRH_SLUG "MARKER1;MARKER2" "queue message" AFTER_SLUG
#   RESET_UTC like 2026-10-17T00:01:00Z; RAFI_DIR / RHRH_DIR kernel folders ('-' = skip); rhrh pushes use kg_rhrh.sh.
# Never submits: daily_submit.sh does that, after submit_gate.py. Logs aggregate status lines only.
set -u
cd "$(dirname "$0")/.." || exit 1
RESET=$1; RAFI_DIR=$2; RHRH_DIR=$3; SLUG=$4; MARKS=$5; MSG=$6; AFTER=$7
LOG=reports/post_reset_push.log
Q=reports/submit_queue.txt
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
target=$(date -u -d "$RESET" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 60; done
say "reset time reached"
PUSHED_V=""
push() {   # $1 = command prefix, $2 = dir; sets PUSHED_V from "Kernel version N successfully pushed"
  for i in $(seq 1 18); do
    out=$($1 kernels push -p "$2" 2>&1 | tail -2 | tr '\n' ' ')
    say "push $2: $out"
    case "$out" in *successfully*)
      PUSHED_V=$(echo "$out" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); return 0 ;; esac
    sleep 600
  done
  return 1
}
RH_OK=1
if [ "$RHRH_DIR" != "-" ]; then push "bash scripts/kg_rhrh.sh" "$RHRH_DIR" && RH_OK=0; fi
RH_V=$PUSHED_V
[ "$RAFI_DIR" != "-" ] && push kaggle "$RAFI_DIR"
PUSHED_V=$RH_V
[ "$RHRH_DIR" = "-" ] && exit 0
[ "$RH_OK" -eq 0 ] || { say "rhrh push failed"; exit 2; }
K="rhrhrhrhrh/$SLUG"
while true; do
  s=$(bash scripts/kg_rhrh.sh kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; exit 3 ;; esac
  sleep 120
done
D=reports/val/$SLUG; mkdir -p "$D"
bash scripts/kg_rhrh.sh kernels output "$K" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$|e2r2_stats[.]json$)' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
[ -s "$D/submission.csv" ] && [ -n "$L" ] || { say "$K missing csv/log"; exit 4; }
IFS=';' read -ra MK <<< "$MARKS"
for m in "${MK[@]}"; do grep -q -- "$m" "$L" || { say "$K marker '$m' not in log: NOT queued"; exit 5; }; done
if grep -q -E "Traceback" "$L"; then say "$K log has a Traceback: NOT queued"; exit 6; fi
if [ -n "${COUNT_CHECK:-}" ]; then   # "text:N" -> the integer printed right after text must be >= N
  ct=${COUNT_CHECK%:*}; cn=${COUNT_CHECK##*:}
  got=$(grep -o -E "$ct [0-9]+" "$L" | grep -o -E '[0-9]+$' | head -1)
  [ -n "$got" ] && [ "$got" -ge "$cn" ] || { say "$K count '$ct' = ${got:-none} < $cn: NOT queued"; exit 8; }
  say "$K $ct $got"
fi
rows=$(($(wc -l < "$D/submission.csv") - 1))
[ "$rows" -eq 400 ] || { say "$K submission rows $rows != 400: NOT queued"; exit 7; }
V=${PUSHED_V:-1}
line="$K|$V|$D/submission.csv|$MSG"
if [ -n "${NO_QUEUE:-}" ]; then   # hold: a later gate (e.g. after_nospece2.sh) queues the line written here
  echo "$line" > "$D/queue_line.txt"
  say "$K v$V smoke checks PASS; NOT queued (NO_QUEUE); line saved to $D/queue_line.txt"
  exit 0
fi
if grep -q "^$AFTER|" "$Q" 2>/dev/null; then
  awk -v a="$AFTER|" -v l="$line" '{print} index($0, a) == 1 {print l}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  say "queued $K v$V after $AFTER"
else
  { echo "$line"; cat "$Q" 2>/dev/null; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
  say "queued $K v$V at front ($AFTER not in queue)"
fi
exit 0
