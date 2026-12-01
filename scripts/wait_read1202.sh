#!/usr/bin/env bash
# 2 Dec 2026: wait for the five 2 Dec submissions (child-146, -145, -147, -149, -148) to finish scoring, then apply the
# pre-registered rules mechanically (D-2026-12-01-17, D-2026-12-02-01) and nothing else:
#   scripts/read_1202.py -> reports/val/read_1202.json
#   queue_child150_for_3Dec   -> child-150's READY line (reports/val/c150n/READY) is appended to the main queue
#   push_child151_152_W15     -> child-151 / child-152 pushed (account 1), commit gates of D-2026-12-01-20, READY lines appended
# Never submits (the hourly submitter does, under its 5/day cap and submit_gate.py). Gives up waiting at 20:00 UTC.
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
Q=$MAIN/reports/submit_queue.txt
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
C=enveda-CASMI26-molecule-id-mass-spectra
st() { timeout 120 kaggle kernels status "rafiurrahman01/$1" 2>&1 | tail -1; }
fin() { case "$1" in *COMPLETE*|*ERROR*|*CANCEL*) return 0 ;; *) return 1 ;; esac; }
qadd() {  # qadd LINE: append unless the kernel is already queued
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_add"
  $PY - "$Q" "$1" <<'EOF'
import sys
q, new = sys.argv[1], sys.argv[2].strip()
lines = [l for l in open(q, encoding='utf-8').read().splitlines() if l.strip()]
if any(l.startswith(new.split('|')[0] + '|') for l in lines):
    print('QUEUE already has', new.split('|')[0])
else:
    lines.append(new)
    open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
    print('QUEUE added', new.split('|')[0])
EOF
}
# ---- 1. wait for the 2 Dec scores
for i in $(seq 1 120); do
  r=$(timeout 180 kaggle competitions submissions -c $C --csv 2>/dev/null | $PY -c "
import sys, csv, io, re
t = sys.stdin.read()
if 'ref,' not in t: print('NOREAD'); sys.exit()
rows = [r for r in csv.DictReader(io.StringIO(t[t.index('ref,'):])) if r.get('date', '').startswith('2026-12-02')]
want = {'146', '145', '147', '149', '148'}
got = {}
for r in rows:
    m = re.match(r'exp002 child-(\d+)', r.get('description') or '')
    if m and m.group(1) in want:
        s = (r.get('status') or '').upper()
        got[m.group(1)] = 'scored' if (r.get('publicScore') or '').strip() else ('error' if 'ERROR' in s else 'pending')
print('DONE' if len(got) == 5 and 'pending' not in got.values() else 'WAIT', sorted(got.items()))
")
  echo "$(date -u +%FT%TZ) $r"
  case "$r" in DONE*) break ;; esac
  [ "$(date -u +%Y%m%d%H)" -ge 2026120220 ] && { echo "gave up waiting at 20:00 UTC; reading what is there"; break; }
  sleep 600
done
# ---- 2. pre-registered reading
$PY scripts/read_1202.py 2>&1 | grep -v -i warning
J=reports/val/read_1202.json
flag() { $PY -c "import json,sys; print(json.load(open('$J'))['decisions'].get('$1', False))"; }
# ---- 3. child-150 to the 3 Dec queue
if [ "$(flag queue_child150_for_3Dec)" = True ]; then
  [ -s reports/val/c150n/READY ] && qadd "$(cat reports/val/c150n/READY)" || echo "child-150 READY missing"
fi
# ---- 4. W15 hedge (D-2026-12-02-01)
if [ "$(flag push_child151_152_W15)" = True ]; then
  declare -A SLUG DIR DONE
  SLUG[c151]=enveda-exp002-c151-icegl514-e1w15;       DIR[c151]=reports/val/c151
  SLUG[c152]=enveda-exp002-c152-icegl514-e1w15-ownq;  DIR[c152]=reports/val/c152
  for tag in c151 c152; do
    r=$(cd EXP/EXP002/kernels && timeout 600 kaggle kernels push -p "${SLUG[$tag]}" 2>&1 | grep -v Warning | tail -1)
    echo "$(date -u +%FT%TZ) push $tag: $r"; echo "$(date -u +%FT%TZ) $tag v1 (D-2026-12-02-01 hedge): $r" >> $MAIN/reports/post_reset_push.log
  done
  for i in $(seq 1 120); do
    for tag in c151 c152; do
      [ -n "${DONE[$tag]:-}" ] && continue
      s=$(st "${SLUG[$tag]}")
      fin "$s" || continue
      DONE[$tag]="$s"; echo "$(date -u +%FT%TZ) $tag: $s"
      D=${DIR[$tag]}; slug=${SLUG[$tag]}; mkdir -p "$D"; ok=1
      for try in 1 2 3; do
        timeout 600 kaggle kernels output "rafiurrahman01/$slug" -p "$D" --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
        [ -s "$D/submission.csv" ] && break; sleep 60
      done
      case "$s" in *COMPLETE*) ;; *) ok=0 ;; esac
      e=$(grep -a -h -oE "E1 finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$e"; [ -n "$e" ] || { echo "no E1 line"; ok=0; }
      ig=$(grep -a -h -oE "ICE\+GL finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$ig"
      echo "$ig" | grep -qE "ice=[1-9][0-9]*, gl=[1-9]" || { echo "ICE / GL did not both run"; ok=0; }
      r=$($PY scripts/genchild_check.py "$D" reports/val/p144b "$tag" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
      echo "$r" | cut -c1-160; case "$r" in OK*) ;; *) ok=0 ;; esac
      msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
      g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
      [ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
      if [ "$ok" = 1 ]; then
        echo "rafiurrahman01/$slug|1|$WT/$D/submission.csv|$msg" > "$D/READY"; echo "=== $tag READY"
      else
        echo "=== $tag NOT READY"
      fi
    done
    [ -n "${DONE[c151]:-}" ] && [ -n "${DONE[c152]:-}" ] && break
    sleep 120
  done
  for tag in c151 c152; do [ -s "${DIR[$tag]}/READY" ] && qadd "$(cat ${DIR[$tag]}/READY)"; done
fi
cut -c1-100 "$Q"
