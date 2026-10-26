#!/usr/bin/env bash
# D-2026-10-26-04 (expA177): when reports/val/nrr/fusion_own_E16.json exists, apply the pre-registered rule to recipe
# a = rrf_w0.25_o1 and b = cons_t0.25_m0.5_o1: pass iff H d >= 0, N_lib d >= -0.002, N_dbdrop d >= -0.002. The passing
# recipe (larger mean d over the three panels; b on a tie) -> child-078b on rhrh, smoke vs child-064b r3, queued after c078.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c078b: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
J=reports/val/nrr/fusion_own_E16.json
for i in $(seq 1 1440); do [ -s "$J" ] && break; sleep 60; done
[ -s "$J" ] || { say "fusion_own_E16.json missing after 24 h"; exit 1; }
R=$(.venv/Scripts/python.exe -c "
import json
p = json.load(open('$J'))['panels']
out = {}
for r, k in (('a', 'rrf_w0.25_o1'), ('b', 'cons_t0.25_m0.5_o1')):
    d = [p[x]['fusions'][k]['d'] for x in ('H', 'N_lib', 'N_dbdrop')]
    out[r] = (d[0] >= 0 and d[1] >= -0.002 and d[2] >= -0.002, sum(d) / 3, d)
ok = [r for r in out if out[r][0]]
pick = max(ok, key=lambda r: (round(out[r][1], 5), r == 'b')) if ok else 'none'
print(pick, json.dumps({r: [out[r][0], round(out[r][1], 4)] + out[r][2] for r in out}))
")
say "expA177 E16 reading: $R"
V=${R%% *}
[ "$V" = none ] && { say "no recipe passes: no child-078b (D-2026-10-26-04)"; exit 0; }
KD=EXP/EXP002/kernels/c078b${V}_c064b_nrr; S=enveda-exp002-c078b${V}-c064b-nrr
if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
  for i in $(seq 1 60); do
    r=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed $S (rhrh)"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused ($S): $r"; sleep 600
  done
else say "restart guard: $S already pushed"; fi
SMOKE_WAIT_MIN=240 bash scripts/smoke_check.sh rhrhrhrhrh "$S" enveda-exp002-c064b-c3sr3-r2b \
  "RERUN False|C3_INSERT_APPLIED|N78_NEURAL_APPLIED" "$(cat $KD/message.txt)" || { say "$S smoke failed"; exit 1; }
grep -q "N78_NEURAL_FAILED" reports/val/$S/*.log && { say "$S neural cell FAILED in smoke"; exit 1; }
Q=reports/submit_queue.txt; QL=reports/val/$S/queue_line.txt; ID=$(cut -d'|' -f1 "$QL")
grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c078b"
if grep -q "^enveda-exp002-c078-c064b-nrr015|" "$Q"; then
  awk -v L="$(cat "$QL")" '{print} /^enveda-exp002-c078-c064b-nrr015\|/ && !d {print L; d=1}' "$Q" > "$Q.tmp" && mv "$Q.tmp" "$Q"
else cat "$QL" >> "$Q"; fi
say "queued $S after c078"; cut -d'|' -f1 "$Q" | tee -a "$LOG"
