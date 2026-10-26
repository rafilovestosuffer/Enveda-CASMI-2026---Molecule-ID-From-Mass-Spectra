#!/usr/bin/env bash
# D-2026-10-26-02 (= D-2026-10-24-19's pre-registered follow-up): when child-068 is scored, if c068 - c060b (0.464) > -0.008
# build on it: child-075b (routing: gated molecules get engine 1's own list) and child-069b (engine 1's generated top-1 kept at
# rank 1 when raw score >= 1.0), both pushed on rhrh's GPU (Rafi's quota is overdrawn), smoke-checked vs child-068's smoke
# and appended to the queue (075b first). Readings vs child-068. c068 <= -0.008 -> neither. Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c068read: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
SC=""
for i in $(seq 1 2880); do
  SC=$(kaggle competitions submissions -c enveda-CASMI26-molecule-id-mass-spectra --csv 2>/dev/null | .venv/Scripts/python.exe -c "
import sys, csv, io
t = sys.stdin.read(); t = t[t.index('fileName') - 4:] if 'fileName' in t else ''
for r in csv.DictReader(io.StringIO(t)):
    if r.get('description', '').startswith('exp002 child-068 ') and 'COMPLETE' in r.get('status', '') and r.get('publicScore'):
        print(r['publicScore']); break
")
  [ -n "$SC" ] && break
  sleep 60
done
[ -n "$SC" ] || { say "child-068 not scored within 48 h"; exit 1; }
D=$(.venv/Scripts/python.exe -c "print(round(float('$SC') - 0.464, 4))")
say "child-068 public $SC, d vs child-060b $D"
.venv/Scripts/python.exe -c "import sys; sys.exit(0 if float('$D') > -0.008 else 1)" || { say "d <= -0.008: child-068 leaves every stack; no c075b / c069b"; exit 0; }
Q=reports/submit_queue.txt
for P in "c075b_c068_route_r1 enveda-exp002-c075b-c068-route-r1 C075_ROUTE" "c069b_c068_gentop1_r2b enveda-exp002-c069b-c068-gentop1-r2b C069_LOCK"; do
  set -- $P; KD=EXP/EXP002/kernels/$1; S=$2; MK=$3
  if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
    for i in $(seq 1 60); do
      r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
      case "$r" in *successfully*) say "pushed $S (rhrh)"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused ($S): $r"; sleep 600
    done
  else say "restart guard: $S already pushed"; fi
done
for P in "c075b_c068_route_r1 enveda-exp002-c075b-c068-route-r1 C075_ROUTE" "c069b_c068_gentop1_r2b enveda-exp002-c069b-c068-gentop1-r2b C069_LOCK"; do
  set -- $P; KD=EXP/EXP002/kernels/$1; S=$2; MK=$3
  MSG="exp002 $(echo $S | sed 's/enveda-exp002-//') = child-068 + the pre-registered follow-up of D-2026-10-24-19 ($MK); D-2026-10-26-02"
  echo "$MSG" > "$KD/message.txt"
  SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c068-c060b-swapg-r2b \
    "RERUN False|$MK" "$MSG" || { say "$S smoke failed"; continue; }
  QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
  grep -q "^$ID|" "$Q" && { say "$ID already queued"; continue; }
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c068r"; cat "$QL" >> "$Q"; say "queued $S (end of queue)"
done
cut -d'|' -f1 "$Q" | tee -a "$LOG"
