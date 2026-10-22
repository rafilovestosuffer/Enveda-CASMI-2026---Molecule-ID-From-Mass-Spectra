#!/usr/bin/env bash
# D-2026-10-22-08: push the three v6lab CPU shards when Rafi CPU slots free, fetch, and apply the reading.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) v6lab: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
for k in ${V5_PUSH:-0 1 2}; do
  for i in $(seq 1 288); do
    r=$(kaggle kernels push -p EXP/EXP002/dreamsfp/kernels/enveda-exp002-v6lab-s$k 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed s$k"; break ;; esac
    sleep 600
  done
done
for k in 0 1 2; do bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-v6lab-s$k reports/val/v6lab-s$k > /dev/null 2>&1; done
.venv/Scripts/python.exe - <<'PY' | tee -a "$LOG"
import json, glob
tot = {}
for f in sorted(glob.glob('reports/val/v6lab-s*/dfp_out/v6lab_*.json')):
    for s, d in json.load(open(f))['summary'].items():
        t = tot.setdefault(s, {})
        for k, v in d.items():
            if isinstance(v, (int, float)): t[k] = t.get(k, 0) + v
out = {}
for s, t in tot.items():
    u = max(t.get('union', 0), 1)
    out[s] = dict(n=t.get('n'), union=t.get('union'), d2=round(t['rank1_d2'] / u, 4), r2b=round(t['rank1_r1i'] / u, 4),
                  mean=round(t['rank1_dr'] / u, 4), top3_d2=round(t['top3_d2'] / u, 4), top3_r2b=round(t['top3_r1i'] / u, 4),
                  diff=round((t['rank1_r1i'] - t['rank1_d2']) / u, 4))
ok = len(glob.glob('reports/val/v6lab-s*/dfp_out/v6lab_*.json')) == 3 and 'nplib' in out
p = ok and (tot['nplib']['rank1_dr'] - tot['nplib']['rank1_r1i']) / max(tot['nplib']['union'], 1) >= 0.005
json.dump(dict(shards_ok=ok, sets=out, mean_ranker=bool(p)), open('reports/val/v6lab_rule.json', 'w'), indent=1)
print('v6lab reading:', json.dumps(out), '| mean ranker:', bool(p), '| shards ok', ok)
PY
