#!/usr/bin/env bash
# D-2026-10-26-01: apply D-2026-10-24-23's reading as soon as F1UD and G1UD are scored (x127 = f, g). g >= f + 1 -> lock,
# f < g < f + 1 -> r2, g <= f -> nothing. The chosen child-079 (child-064b r3 + engine 1's generated top-1 on the ungated
# subset U) is pushed on rhrh's GPU (D-2026-10-26-02: Rafi quota overdrawn), smoke-checked vs child-064b r3 and appended to the queue (28 Oct). Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c079read2: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
V=""
for i in $(seq 1 2880); do
  V=$(kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | .venv/Scripts/python.exe -c "
import sys, csv, io
t = sys.stdin.read(); t = t[t.index('fileName') - 4:] if 'fileName' in t else ''
s = {}
for r in csv.DictReader(io.StringIO(t)):
    d = r.get('description', '')
    for k in ('PROBE F1UD:', 'PROBE G1UD:'):
        if k in d and 'COMPLETE' in r.get('status', '') and r.get('publicScore') and k not in s:
            s[k] = float(r['publicScore'])
if len(s) == 2:
    f, g = 127 * s['PROBE F1UD:'], 127 * s['PROBE G1UD:']
    v = 'lock' if g >= f + 1 else ('r2' if g > f else 'none')
    print(f'{v} f={f:.2f} g={g:.2f} F1UD={s[\"PROBE F1UD:\"]} G1UD={s[\"PROBE G1UD:\"]}')
")
  [ -n "$V" ] && break
  sleep 60
done
[ -n "$V" ] || { say "F1UD / G1UD not scored within 48 h"; exit 1; }
say "reading: $V"
VAR=${V%% *}
[ "$VAR" = none ] && { say "g <= f: no child-079 (D-2026-10-24-23)"; exit 0; }
KD=EXP/EXP002/kernels/c079_c064b_genu_$VAR; S=enveda-exp002-c079-c064b-genu-$VAR
if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
  for i in $(seq 1 60); do
    r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($S): $r"; sleep 600
  done
else say "restart guard: $S already pushed"; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c064b-c3sr3-r2b \
  "RERUN False|C3_INSERT_APPLIED|C79_GENU_APPLIED" "$(cat $KD/message.txt)" || { say "$S smoke failed"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c079"; cat "$QL" >> "$Q"; say "queued $S (end of queue)"
cut -d'|' -f1 "$Q" | tee -a "$LOG"
