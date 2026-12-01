#!/usr/bin/env bash
# 1 Dec, after the stuck-QUEUED reset (D-2026-12-01-14 / -20): child-147 was deleted and re-pushed as a fresh v1 (guard-fallback
# build), child-149 v2 (E1 first) pushed, child-150 deleted (fresh v1 E1-first build pushed here when a slot frees).
# Commit gates: E1 line, ICE+GL line with ice > 0 and gl > 0, genchild_check vs P144B, submit_gate. Queue actions (main checkout):
#   child-147 pass -> its queue line is rewritten to the new commit (version 1, new file, new message); fail -> the line is removed
#   child-149 pass -> replaces the P144B line, inserted after child-147 (before 23:55 UTC; else P144B stays)
#   child-150 -> READY file only (3 Dec, needs the 2 Dec reading). Never submits.
set -u
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-scoring-analysis-cffa37
MAIN=/c/Users/Rafi/Desktop/ENVEDA-CASMI
Q=$MAIN/reports/submit_queue.txt
cd "$WT" || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONIOENCODING=utf-8 PYTHONUTF8=1
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
st() { timeout 120 kaggle kernels status "rafiurrahman01/$1" 2>&1 | tail -1; }
fin() { case "$1" in *COMPLETE*|*ERROR*|*CANCEL*) return 0 ;; *) return 1 ;; esac; }
declare -A SLUG VER DIR DONE OKK
SLUG[c147]=enveda-exp002-c147-icegl514-e1;         VER[c147]=1; DIR[c147]=reports/val/c147n
SLUG[c149]=enveda-exp002-c149-icegl514-e1w3;       VER[c149]=2; DIR[c149]=reports/val/c149v2
SLUG[c150]=enveda-exp002-c150-icegl514-e1w3-ownq;  VER[c150]=1; DIR[c150]=reports/val/c150n
pushed150=0
qedit() {  # qedit MODE KEY [NEWLINE]: MODE replace | remove | swap149
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_$1"
  $PY - "$Q" "$@" <<'EOF'
import sys
q, mode, key = sys.argv[1], sys.argv[2], sys.argv[3] + '|'
new = sys.argv[4].strip() if len(sys.argv) > 4 else None
lines = open(q, encoding='utf-8').read().splitlines()
hit = [i for i, l in enumerate(lines) if l.startswith(key)]
if mode == 'replace':
    assert len(hit) == 1, hit
    lines[hit[0]] = new
elif mode == 'remove':
    lines = [l for i, l in enumerate(lines) if i not in hit]
elif mode == 'swap149':
    assert not hit, 'child-149 already queued'
    lines = [l for l in lines if not l.startswith('rafiurrahman01/enveda-exp002-p144b-icegl514|')]
    k = next((i + 1 for i, l in enumerate(lines) if l.startswith('rafiurrahman01/enveda-exp002-c147-icegl514-e1|')), len(lines))
    lines.insert(k, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
print('QUEUE', mode, key, 'ok')
EOF
}
check() {  # check TAG -> sets OKK[TAG]
  local tag=$1 slug=${SLUG[$1]} D=${DIR[$1]} ok=1
  mkdir -p "$D"
  for try in 1 2 3; do
    timeout 600 kaggle kernels output "rafiurrahman01/$slug" -p "$D" --file-pattern '(^submission[.]csv$|^gens_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
    [ -s "$D/submission.csv" ] && break
    sleep 60
  done
  case "${DONE[$tag]}" in *COMPLETE*) ;; *) ok=0 ;; esac
  e=$(grep -a -h -oE "E1 finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$e"; [ -n "$e" ] || { echo "no E1 line"; ok=0; }
  ig=$(grep -a -h -oE "ICE\+GL finished[^\\\"]{0,80}" $D/*.log 2>/dev/null | sort -u); echo "$ig"
  echo "$ig" | grep -qE "ice=[1-9][0-9]*, gl=[1-9]" || { echo "ICE / GL did not both run"; ok=0; }
  r=$($PY scripts/genchild_check.py "$D" reports/val/p144b "$tag" g2m "$slug" 1 --lists-advisory 2>&1 | tail -1)
  echo "$r" | cut -c1-160; case "$r" in OK*) ;; *) ok=0 ;; esac
  local msg; msg=$(tr -d '\r\n' < EXP/EXP002/kernels/$slug/message.txt)
  g=$(cd $MAIN && $PY scripts/submit_gate.py --file "$WT/$D/submission.csv" --message "$msg" 2>&1 | grep -c "GATE PASS")
  [ "$g" = 1 ] || { echo "submit_gate did not pass"; ok=0; }
  OKK[$tag]=$ok
  [ "$ok" = 1 ] && echo "rafiurrahman01/$slug|${VER[$tag]}|$WT/$D/submission.csv|$msg" > "$D/READY"
  echo "=== $tag v${VER[$tag]}: ${DONE[$tag]} -> $([ "$ok" = 1 ] && echo READY || echo 'NOT READY')"
}
for i in $(seq 1 90); do
  for tag in c147 c149 c150; do
    [ -n "${DONE[$tag]:-}" ] && continue
    [ "$tag" = c150 ] && [ "$pushed150" = 0 ] && continue
    s=$(st "${SLUG[$tag]}")
    if fin "$s"; then
      DONE[$tag]="$s"; echo "$(date -u +%FT%TZ) $tag: $s"
      check $tag
      if [ "$tag" = c147 ]; then
        if [ "${OKK[c147]}" = 1 ]; then qedit replace "rafiurrahman01/${SLUG[c147]}" "$(cat ${DIR[c147]}/READY)"
        else qedit remove "rafiurrahman01/${SLUG[c147]}"; fi
      fi
      if [ "$tag" = c149 ] && [ "${OKK[c149]}" = 1 ] && [ "$(date -u +%H%M)" -lt 2355 ]; then
        qedit swap149 "rafiurrahman01/${SLUG[c149]}" "$(cat ${DIR[c149]}/READY)"
      fi
    fi
  done
  if [ "$pushed150" = 0 ] && { [ -n "${DONE[c147]:-}" ] || [ -n "${DONE[c149]:-}" ]; }; then
    r=$(cd EXP/EXP002/kernels && timeout 600 kaggle kernels push -p "${SLUG[c150]}" 2>&1 | grep -v Warning | tail -1)
    echo "$(date -u +%FT%TZ) push c150: $r"; echo "$(date -u +%FT%TZ) c150 fresh v1 (E1 first, D-2026-12-01-20): $r" >> $MAIN/reports/post_reset_push.log
    case "$r" in *successfully*) pushed150=1 ;; esac
  fi
  [ -n "${DONE[c147]:-}" ] && [ -n "${DONE[c149]:-}" ] && [ -n "${DONE[c150]:-}" ] && break
  if [ "$(date -u +%H%M)" -ge 2350 ] && [ -z "${DONE[c147]:-}" ]; then
    echo "$(date -u +%FT%TZ) child-147 not finished by 23:50 UTC: its line is removed"; qedit remove "rafiurrahman01/${SLUG[c147]}"; DONE[c147]=timeout
  fi
  sleep 120
done
cut -c1-100 "$Q"
