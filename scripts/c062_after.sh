#!/usr/bin/env bash
# D-2026-10-22-02: child-062 (child-060 + r2b ordering of the PubChem-only list) is smoked only if r2b passes rule (iii)
# (D-2026-10-20-16: pcwin "A+B+ours|fp+pop0.25 - A+B|fp+pop0.25" CI90 upper >= 0) AND the matching child-060 base
# smoked OK. Then it goes into the queue right after the child-060 lines. Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c062: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
J=reports/val/dfp-pcwin-r2b/dfp_out/pcwin_eval.json
for i in $(seq 1 4320); do [ -s "$J" ] && break; sleep 60; done
[ -s "$J" ] || { say "no pcwin-r2b result after 72 h"; exit 3; }
R=$(.venv/Scripts/python.exe -c "
import json
d = json.load(open('$J'))['paired']['A+B+ours|fp+pop0.25 - A+B|fp+pop0.25']
f = json.load(open('$J'))['paired']['A+B+ours|fp_only - A+B|fp_only']
print('PASS' if d['ci90'][1] >= 0 else 'FAIL', round(d['diff'], 4), d['ci90'], d['wins'], d['losses'], '| fp-only', round(f['diff'], 4), [round(x, 4) for x in f['ci90']])")
say "r2b rule (iii): $R"
echo "$R" > reports/val/dfp_v2_r2b_rule_iii.txt
case "$R" in PASS*) ;; *) say "rule (iii) failed: no child-062"; exit 0 ;; esac
B=""
for i in $(seq 1 720); do                       # up to 60 h: until a child-060 smoke result exists
  [ -s reports/val/enveda-exp002-c060a-gluzdov-v18/queue_line.txt ] && { B=a; break; }
  grep -q "c060a smoke failed" "$LOG" && [ -s reports/val/enveda-exp002-c060b-gluzdov-v18/queue_line.txt ] && { B=b; break; }
  grep -q "no c060 variant passed" "$LOG" && break
  sleep 300
done
[ -n "$B" ] || { say "no child-060 base smoked OK: no child-062"; exit 4; }
D=EXP/EXP002/kernels/c062${B}_r2b; S=enveda-exp002-c062${B}-r2b
for i in $(seq 1 30); do
  r=$(kaggle kernels push -p "$D" 2>&1 | tail -1)
  case "$r" in *successfully*) say "pushed $S"; break ;; esac
  say "push refused: $r"; sleep 600
done
SMOKE_WAIT_MIN=180 bash scripts/smoke_check.sh rafiurrahman01 "$S" "enveda-exp002-c060${B}-gluzdov-v18" \
  "RERUN False|child-062 DreamsFP-v2:|child-062: zE for|N1_CHALLENGER_FINAL" \
  "exp002 child-062${B} = child-060${B} (gluzdov v18 fork) + our DreamsFP-v2 r2b ordering the PubChem-only list (A+B part -> A+B+r2b mean, gates unchanged); D-2026-10-22-02" \
  || { say "c062 smoke failed"; exit 6; }
QL=reports/val/$S/queue_line.txt; Q=reports/submit_queue.txt
ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && { say "$ID already queued"; exit 0; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c062"
.venv/Scripts/python.exe - "$Q" "$QL" <<'PY'
import sys
q, ql = sys.argv[1], sys.argv[2]
lines = open(q, encoding='utf-8').read().splitlines(); new = open(ql, encoding='utf-8').read().strip()
pos = max([i + 1 for i, l in enumerate(lines) if '-c060' in l.split('|')[0]] or [0])
lines.insert(pos, new)
open(q, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines) + '\n')
PY
say "queued $ID"; cut -d'|' -f1 "$Q" | head -n 6 | tee -a "$LOG"
