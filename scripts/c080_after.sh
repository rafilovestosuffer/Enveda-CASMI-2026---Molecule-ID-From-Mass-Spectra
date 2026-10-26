#!/usr/bin/env bash
# D-2026-10-26-05: child-080 on rhrh. (1) code-path test t-c080 (every molecule gated): PASS iff COMPLETE, no Traceback,
# C80_GEN_APPLIED with recorded > 0 and candidates_inserted > 0. (2) child-080 itself: smoke vs child-060b, queued before
# lean-V0 (27 Oct). Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c080: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
R() { bash scripts/kg_rhrh.sh "$@"; }
push() {   # <dir> <slug>
  if needs_push_dir bash scripts/kg_rhrh.sh "$1"; then
    for i in $(seq 1 60); do
      r=$(R kernels push -p "$1" 2>&1 | tail -1)
      case "$r" in *successfully*) say "pushed $2 (rhrh)"; return 0 ;; esac
      [ $((i % 6)) = 1 ] && say "push refused ($2): $r"; sleep 600
    done; return 1
  else say "restart guard: $2 already pushed"; fi
}
push EXP/EXP002/kernels/t_c080_c068_gen3_r2 enveda-exp002-t-c080-c068-gen3-r2
push EXP/EXP002/kernels/c080_c068_gen3_r2 enveda-exp002-c080-c068-gen3-r2
T=enveda-exp002-t-c080-c068-gen3-r2; D=reports/val/$T; mkdir -p "$D"
for i in $(seq 1 300); do s=$(R kernels status rhrhrhrhrh/$T 2>&1 | tail -1); case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break;; esac; sleep 60; done
say "t-c080 status: ${s##* }"
PYTHONUTF8=1 R kernels output rhrhrhrhrh/$T -p "$D" --file-pattern '[.]log$' -o >/dev/null 2>&1
L=$(ls "$D"/*.log 2>/dev/null | head -1)
A=$(.venv/Scripts/python.exe -c "import json,sys; print(next((e.get('data','').strip() for e in json.load(open(sys.argv[1],encoding='utf-8')) if 'C80_GEN_APPLIED' in e.get('data','')), ''))" "$L" 2>/dev/null)   # 26 Oct fix: the log is JSON with escaped quotes
say "t-c080: $A | tracebacks $(grep -c Traceback "$L" 2>/dev/null) | swap-pass failures $(grep -c 'child-080 SWAP pass failed' "$L" 2>/dev/null)"
.venv/Scripts/python.exe -c "
import json, sys
a = '''$A'''.replace('C80_GEN_APPLIED', '').strip()
d = json.loads(a) if a else {}
sys.exit(0 if d.get('recorded', 0) > 0 and d.get('candidates_inserted', 0) > 0 else 1)" && ! grep -q Traceback "$L" || { say "t-c080 code-path test FAILED: child-080 not queued"; exit 1; }
say "t-c080 code-path test PASS"
S=enveda-exp002-c080-c068-gen3-r2
SMOKE_WAIT_MIN=300 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c060b-gluzdov-v18 \
  "RERUN False|C80_GEN_APPLIED|N1_CHALLENGER_FINAL" "$(cat EXP/EXP002/kernels/c080_c068_gen3_r2/message.txt)" || { say "$S smoke failed"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c080"
if grep -q "^enveda-exp002-probe-lean-v0|" "$Q"; then
  awk -v L="$(cat "$QL")" '/^enveda-exp002-probe-lean-v0\|/ && !d {print L; d=1} {print}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
else cat "$QL" >> "$Q"; fi
say "queued $S before lean-V0"; cut -d'|' -f1 "$Q" | tee -a "$LOG"
