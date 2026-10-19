#!/usr/bin/env bash
# RESUME copy (17 Oct 05:10 UTC): the original was stopped in its full download; this downloads only the gate files.
# After the nospece2 panel (expA73): download it, run the pre-registered child-028 gate (EXP/EXP002/harness/c028_gate.py)
# and, only on PASS, queue the child-028 line that post_reset_push.sh saved (NO_QUEUE) behind the c027 entry.
# usage: scripts/after_nospece2.sh      (run after post_reset_push.sh has pushed the panel). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
K=rafiurrahman01/enveda-exp002-npx-nospece2-ccby
D=reports/val/enveda-exp002-npx-nospece2-ccby
LINE=reports/val/enveda-exp002-c028-c027-e1alllock/queue_line.txt
AFTER=rhrhrhrhrh/enveda-exp002-c027-c026-fraggap
Q=reports/submit_queue.txt
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
for i in $(seq 1 200); do        # up to ~16 h
  s=$(kaggle kernels status "$K" 2>&1 | tail -1)
  case "$s" in *COMPLETE*) break ;; *ERROR*|*CANCEL*) say "$K FAILED: $s"; exit 3 ;; esac
  sleep 300
done
case "$s" in *COMPLETE*) ;; *) say "$K not complete after waiting: $s"; exit 4 ;; esac
mkdir -p "$D"
kaggle kernels output "$K" -p "$D" --file-pattern "(npx/|npx_summary/|[.]log$|submission)" -o >/dev/null 2>&1   # gate files only (the full output carries large work dirs)
for f in fuse.py gl_fuse.py; do    # paginated downloads have dropped these helpers before; same sha as the dbdrop copy
  if [ ! -s "$D/npx/fwd/$f" ]; then
    mkdir -p "$D/npx/fwd"; cp "reports/val/enveda-exp002-npx-dbdrop-full/npx/fwd/$f" "$D/npx/fwd/$f"
    say "copied npx/fwd/$f from the dbdrop panel (missing in download)"
  fi
done
[ -s "$D/npx_summary/channel_health.json" ] || { say "$K: channel_health.json missing in download"; exit 5; }
r=$(.venv/Scripts/python.exe EXP/EXP002/harness/c028_gate.py 2>&1 | grep "C028 GATE" | tail -1)
say "$r"
case "$r" in *"C028 GATE PASS"*) ;; *) say "child-028 NOT queued (gate did not pass)"; exit 6 ;; esac
[ -s "$LINE" ] || { say "child-028 queue line missing ($LINE): smoke not checked, NOT queued"; exit 7; }
line=$(cat "$LINE")
if grep -qF -- "$(echo "$line" | cut -d'|' -f4)" "$Q" 2>/dev/null; then say "child-028 already queued"; exit 0; fi
if grep -q "^$AFTER|" "$Q" 2>/dev/null; then
  awk -v a="$AFTER|" -v l="$line" '{print} index($0, a) == 1 {print l}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  say "queued child-028 after $AFTER"
else
  { echo "$line"; cat "$Q" 2>/dev/null; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
  say "queued child-028 at front"
fi
exit 0
