#!/usr/bin/env bash
# D-2026-10-23-10: the k4 replicate of the hard-negative recipe. (1) wait for shahedtheboss/enveda-exp002-dfp-v2-r3he
# (TPU), fetch small outputs, part 1 = frozen evaluator (A+B+r3he) - (A+B+r2e); (2) class-3 lab v7 on k4's CPU (r2e at
# its in-kernel step 12000 as C['r1i'], r3he at its in-kernel step as C['x2']; 3 shards), part 2 = paired mean
# reciprocal-rank difference over recovered truths. Writes reports/val/dfp_v2_r3he_lab.json. Never queues or submits.
# Launch detached like chains_up.sh; relaunch after a reboot if that file does not exist (check `kernels status` first).
set -u
cd "$(dirname "$0")/.." || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) r3he: $*" | tee -a "$LOG"; }
bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-dfp-v2-r3he reports/val/dfp-v2-r3he k4 > tmp/chains/r3he_fetch.log 2>&1
P1=$(.venv/Scripts/python.exe - <<'PY'
import json, os, sys
sys.path.insert(0, 'EXP/EXP002/dreamsfp')
import analyze_eval as AE
d3, d2 = 'reports/val/dfp-v2-r3he/dfp_out', 'reports/val/dfp-v2-r2e/dfp_out'
try:
    a = AE.load(os.path.join(d2, 'dfp_v2_r2e_ev_eval_A+B+ours.parquet'))
    b = AE.load(os.path.join(d3, 'dfp_v2_r3he_ev_eval_A+B+ours.parquet'))
    sm = json.load(open(os.path.join(d3, 'dfp_v2_r3he_ev_summary.json')))
except Exception as e:
    print(json.dumps(dict(error=repr(e)[:120]))); sys.exit(0)
key = ['q', 'qset', 'level', 'sid', 'pid']
same = a[key].sort_values('q').reset_index(drop=True).equals(b[key].sort_values('q').reset_index(drop=True))
r = AE.rule(a, b) if same else 'queries differ'
out = dict(r3he_best_step=sm.get('best_step'), vs_r2e=r, part1_pass=bool(isinstance(r, dict) and r['mean_clean_diff'] >= -0.005))
json.dump(out, open('reports/val/dfp_v2_r3he_vs_r2e.json', 'w'), indent=1)
print(json.dumps({k: (v if not isinstance(v, dict) else {x: y for x, y in v.items() if x != 'per_set'}) for k, v in out.items()}))
PY
)
chk=$(grep -o "hard negatives k=[^\"]*" reports/val/dfp-v2-r3he/*.log 2>/dev/null | head -1)
say "part 1: $chk | $P1"
case "$P1" in *r3he_best_step*) ;; *) say "no part-1 reading: lab not run"; exit 3 ;; esac
X2=$(.venv/Scripts/python.exe -c "
import json; s = json.load(open('reports/val/dfp_v2_r3he_vs_r2e.json')).get('r3he_best_step')
print('dfp_v2_r3he.pt' if int(s) == 24000 else 'dfp_v2_r3he_s%d.pt' % int(s))")
for s in 0 1 2; do
  .venv/Scripts/python.exe - "$s" "$X2" <<'PY'
import json, sys
s, x2 = int(sys.argv[1]), sys.argv[2]
ph = [{"name": f"v7lab{s}", "entry": "genlab_v7.py", "device": "cpu", "v4code": "__DIR__casmi26-v4b-models/**/casmi/engine.py",
       "sim1x": "__FIND__sim1x_oof_np_nplib.parquet", "d2": "__FIND__casmi26-dreamsfp-d2/dreamsfp_d2.pt",
       "swaplib": "__FIND__swaplib.parquet", "v3mod": "__DIR__casmi26-v3-models/fpnet_0.pt", "shard": s, "n_shards": 3,
       "out_dir": "/kaggle/working/dfp_out", "r1i": "__FIND__dfp_v2_r2e_s12000.pt", "x2": "__FIND__" + x2}]
json.dump(ph, open(f'EXP/EXP002/dreamsfp/phases_v7lab_k4_{s}.json', 'w'))
PY
  .venv/Scripts/python.exe EXP/EXP002/dreamsfp/build_kernel.py --slug enveda-exp002-v7lab-k4-s$s --owner shahedtheboss \
    --phases EXP/EXP002/dreamsfp/phases_v7lab_k4_$s.json --cpu --extra_src genlab_v7.py \
    --extra_ds ahmedberatozer/casmi26-v3-models,ahmedberatozer/casmi26-v4b-models,ahmedberatozer/casmi26-dreamsfp-d2,ahmedberatozer/casmi26-sim1x-oof,shahedtheboss/enveda-swaplib \
    --kernel_sources shahedtheboss/enveda-exp002-dfp-v2-r2e,shahedtheboss/enveda-exp002-dfp-v2-r3he \
    --out EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-v7lab-s$s >/dev/null || { say "build failed s$s"; exit 4; }
  if needs_push_dir bash scripts/kg_k4.sh EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-v7lab-s$s; then   # restart guard (D-2026-10-24-13)
      for i in $(seq 1 60); do
        o=$(bash scripts/kg_k4.sh kernels push -p EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-v7lab-s$s 2>&1 | tail -1)
        case "$o" in *successfully*) say "pushed lab s$s"; break ;; esac
        [ $((i % 6)) = 1 ] && say "push refused (s$s): $o"
        sleep 600
      done
  else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-v7lab-s$s already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
done
for s in 0 1 2; do
  bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-v7lab-k4-s$s reports/val/v7lab-k4-s$s k4 > tmp/chains/v7lab_k4_fetch_s$s.log 2>&1
done
r=$(.venv/Scripts/python.exe - <<'PY'
import glob, json
import numpy as np, pandas as pd
fs = sorted(glob.glob('reports/val/v7lab-k4-s*/dfp_out/v7lab_*.parquet'))
R = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
g = R[(R.U_gen == 1) & (R.rank_r1i >= 1) & (R.rank_x2 >= 1)]
d = (1.0 / g.rank_x2 - 1.0 / g.rank_r1i).values
rng = np.random.default_rng(1)
bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
out = dict(shards=len(fs), queries=len(R), recovered=len(g), mean_rr_diff=round(float(d.mean()), 4),
           ci90=[round(float(np.quantile(bs, 0.05)), 4), round(float(np.quantile(bs, 0.95)), 4)],
           by_fold={fo: dict(n=int(len(x)), rank1_r2e=round(float((x.rank_r1i == 1).mean()), 3), rank1_r3he=round(float((x.rank_x2 == 1).mean()), 3),
                             mrr_r2e=round(float((1 / x.rank_r1i).mean()), 4), mrr_r3he=round(float((1 / x.rank_x2).mean()), 4))
                    for fo, x in g.groupby('fold')})
p1 = json.load(open('reports/val/dfp_v2_r3he_vs_r2e.json'))
out['part1_pass'] = p1.get('part1_pass'); out['replicate_agrees'] = bool(out['part1_pass'] and out['mean_rr_diff'] > 0)
json.dump(out, open('reports/val/dfp_v2_r3he_lab.json', 'w'), indent=1)
print(json.dumps(out))
PY
)
say "part 2 (D-2026-10-23-10): $r"
