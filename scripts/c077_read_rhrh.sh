#!/usr/bin/env bash
# D-2026-10-25-08: apply D-2026-10-24-20's reading as soon as F1G and G1G are scored (x127 = f, g). g >= f + 1 -> lock,
# 1 <= g < f + 1 -> r2, g < 1 -> nothing. The chosen child-077 (c060b, committed) is queued before lean-V0; the same variant
# on child-064b r3 (child-077s, Rafi) is pushed, smoke-checked vs child-064b r3 and queued right after it. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c077read2: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
V=""
for i in $(seq 1 2880); do   # up to 48 h
  V=$(kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | .venv/Scripts/python.exe -c "
import sys, csv, io
t = sys.stdin.read(); t = t[t.index('fileName') - 4:] if 'fileName' in t else ''
s = {}
for r in csv.DictReader(io.StringIO(t)):
    d = r.get('description', '')
    for k in ('PROBE F1G:', 'PROBE G1G:'):
        if k in d and 'COMPLETE' in r.get('status', '') and r.get('publicScore') and k not in s:
            s[k] = float(r['publicScore'])
if len(s) == 2:
    f, g = 127 * s['PROBE F1G:'], 127 * s['PROBE G1G:']
    v = 'lock' if g >= f + 1 else ('r2' if g >= 1 else 'none')
    print(f'{v} f={f:.2f} g={g:.2f} F1G={s[\"PROBE F1G:\"]} G1G={s[\"PROBE G1G:\"]}')
")
  [ -n "$V" ] && break
  sleep 60
done
[ -n "$V" ] || { say "F1G / G1G not scored within 48 h"; exit 1; }
say "reading: $V"
VAR=${V%% *}
[ "$VAR" = none ] && { say "g < 1: no child-077 queued (D-2026-10-24-20)"; exit 0; }
Q=reports/submit_queue.txt
ins_before_v0() {   # <queue line file>
  local L; L=$(cat "$1"); local ID; ID=$(cut -d'|' -f1 "$1")
  grep -q "^$ID|" "$Q" && { say "$ID already queued"; return 0; }
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c077"
  if grep -q "^enveda-exp002-probe-lean-v0|" "$Q"; then
    awk -v L="$L" '/^enveda-exp002-probe-lean-v0\|/ && !d {print L; d=1} {print}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
  else echo "$L" >> "$Q"; fi
  say "queued $ID before lean-V0"
}
ins_before_v0 reports/val/enveda-exp002-c077-c060b-gen1-$VAR/queue_line.txt
KD=EXP/EXP002/kernels/c077s_c064b_gen1_$VAR; S=enveda-exp002-c077s-c064b-gen1-$VAR
if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
  for i in $(seq 1 60); do
    r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($S): $r"; sleep 600
  done
else say "restart guard: $S already pushed"; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c064b-c3sr3-r2b \
  "RERUN False|C3_INSERT_APPLIED|C77_GEN1_APPLIED" "$(cat $KD/message.txt)" || { say "$S smoke failed"; exit 1; }
ins_before_v0 reports/val/$S/queue_line.txt
cut -d'|' -f1 "$Q" | tee -a "$LOG"
