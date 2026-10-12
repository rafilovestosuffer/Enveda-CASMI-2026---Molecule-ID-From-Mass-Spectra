#!/usr/bin/env bash
# Wait for kernel commit runs, download outputs, sanity-check the log, then PREPEND them to reports/submit_queue.txt.
# usage: [AFTER=slug] scripts/queue_after_commit.sh "slug|version|marker|message" ...   (marker must appear in the log; AFTER inserts behind that queued slug, else at the front)
set -u
cd "$(dirname "$0")/.." || exit 1
Q=reports/submit_queue.txt
ready=()
for spec in "$@"; do
  IFS='|' read -r K V MARK M <<< "$spec"
  while true; do
    s=$(kaggle kernels status "rafiurrahman01/$K" 2>&1 | tail -1)
    case "$s" in
      *COMPLETE*) break ;;
      *ERROR*|*CANCEL*) echo "$(date -u +%FT%TZ) $K FAILED: $s"; continue 2 ;;
    esac
    sleep 120
  done
  D=reports/val/$K; mkdir -p "$D"
  kaggle kernels output "rafiurrahman01/$K" -p "$D" --file-pattern '(^submission[.]csv$|[.]log$)' -o >/dev/null 2>&1
  L=$(ls "$D"/*.log 2>/dev/null | head -1)
  if [ ! -s "$D/submission.csv" ] || [ -z "$L" ]; then echo "$(date -u +%FT%TZ) $K missing csv/log"; continue; fi
  if ! grep -q "$MARK" "$L"; then echo "$(date -u +%FT%TZ) $K marker '$MARK' not in log"; continue; fi
  if grep -q -E "Traceback|Error:|FAILED" "$L"; then echo "$(date -u +%FT%TZ) $K log has error lines:"; grep -o -E "(Traceback|[A-Za-z]*Error:|[A-Z]+ FAILED)[^\"]{0,120}" "$L" | head -5; fi
  grep -o -E "child-01[0-9][^\"]{0,160}" "$L" | head -4
  ready+=("$K|$V|$D/submission.csv|$M")
  echo "$(date -u +%FT%TZ) $K ready"
done
if [ ${#ready[@]} -gt 0 ]; then
  if [ -n "${AFTER:-}" ] && grep -q "^$AFTER|" "$Q"; then   # AFTER=<slug>: insert right after that queued entry
    printf '%s\n' "${ready[@]}" > "$Q.ins"
    awk -v a="$AFTER|" -v f="$Q.ins" '{print} index($0, a) == 1 {while ((getline l < f) > 0) print l}' "$Q" > "$Q.tmp" \
      && mv "$Q.tmp" "$Q"; rm -f "$Q.ins"
    echo "queued after $AFTER:"
  else
    { printf '%s\n' "${ready[@]}"; cat "$Q"; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
    echo "queued at front:"
  fi
  cut -d'|' -f1,2 "$Q" | head -n 6
fi
