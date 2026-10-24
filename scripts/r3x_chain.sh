#!/usr/bin/env bash
# D-2026-10-24-17: stronger hard negatives r3x (hard_k 24 of 63 from the 8 most Tanimoto-similar window structures; r3h's
# seed 15 / data stream / 24k steps) on rhrh's TPU, read paired against r3h (hard_k 16 / hard_m 32): part 1 frozen evaluator
# (A+B+r3x) - (A+B+r3h) mean clean diff >= -0.005; part 2 class-3 lab v7 (r3h and r3x rank identical candidates, 3 shards on
# rhrh CPU) mean reciprocal-rank difference CI90 lower > 0. Writes reports/val/dfp_v2_r3x_lab.json. Never queues or submits.
# Run by the watchdog (run_chain.sh); restart-safe (push guards).
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) r3x: $*" | tee -a "$LOG"; }
KD=EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-dfp-v2-r3x
if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
  for i in $(seq 1 72); do
    o=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
    case "$o" in *successfully*) say "pushed enveda-exp002-dfp-v2-r3x (rhrh TPU)"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $o"
    sleep 600
  done
else say "restart guard: r3x already pushed"; fi
bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-dfp-v2-r3x reports/val/dfp-v2-r3x rhrh > tmp/chains/r3x_fetch.log 2>&1
chk=$(grep -o "hard negatives k=[^\"]*" reports/val/dfp-v2-r3x/*.log 2>/dev/null | head -1)
P1=$(.venv/Scripts/python.exe - <<'PY'
import json, os, sys
sys.path.insert(0, 'EXP/EXP002/dreamsfp')
import analyze_eval as AE
try:
    a = AE.load('reports/val/dfp-v2-r3h/dfp_out/dfp_v2_r3h_ev_eval_A+B+ours.parquet')
    b = AE.load('reports/val/dfp-v2-r3x/dfp_out/dfp_v2_r3x_ev_eval_A+B+ours.parquet')
    key = ['q', 'qset', 'level', 'sid', 'pid']
    same = a[key].sort_values('q').reset_index(drop=True).equals(b[key].sort_values('q').reset_index(drop=True))
    r = AE.rule(a, b) if same else 'queries differ'
    sm = json.load(open('reports/val/dfp-v2-r3x/dfp_out/dfp_v2_r3x_ev_summary.json'))
    out = dict(r3x_best_step=sm.get('best_step'), vs_r3h=r, part1_pass=bool(isinstance(r, dict) and r['mean_clean_diff'] >= -0.005))
except Exception as e:
    out = dict(error=repr(e)[:200], part1_pass=False)
json.dump(out, open('reports/val/dfp_v2_r3x_vs_r3h.json', 'w'), indent=1)
print(json.dumps({k: (v if k != 'vs_r3h' or not isinstance(v, dict) else {x: y for x, y in v.items() if x != 'per_set'}) for k, v in out.items()}))
PY
)
say "part 1 (D-2026-10-24-17): $chk | $P1"
case "$P1" in *r3x_best_step*) ;; *) say "no part-1 reading: lab not run"; exit 3 ;; esac
X2=$(.venv/Scripts/python.exe -c "
import json; s = int(json.load(open('reports/val/dfp_v2_r3x_vs_r3h.json')).get('r3x_best_step') or 24000)
print('dfp_v2_r3x.pt' if s == 24000 else 'dfp_v2_r3x_s%d.pt' % s)")
for s in 0 1 2; do
  .venv/Scripts/python.exe - "$s" "$X2" <<'PY'
import json, sys
s, x2 = int(sys.argv[1]), sys.argv[2]
ph = [{"name": f"v7labx{s}", "entry": "genlab_v7.py", "device": "cpu", "v4code": "__DIR__casmi26-v4b-models/**/casmi/engine.py",
       "sim1x": "__FIND__sim1x_oof_np_nplib.parquet", "d2": "__FIND__casmi26-dreamsfp-d2/dreamsfp_d2.pt",
       "swaplib": "__FIND__swaplib.parquet", "v3mod": "__DIR__casmi26-v3-models/fpnet_0.pt", "shard": s, "n_shards": 3,
       "out_dir": "/kaggle/working/dfp_out", "r1i": "__FIND__dfp_v2_r3h_s12000.pt", "x2": "__FIND__" + x2}]
json.dump(ph, open(f'EXP/EXP002/dreamsfp/phases_v7labx_{s}.json', 'w'))
PY
  .venv/Scripts/python.exe EXP/EXP002/dreamsfp/build_kernel.py --slug enveda-exp002-v7labx-s$s --owner rhrhrhrhrh \
    --phases EXP/EXP002/dreamsfp/phases_v7labx_$s.json --cpu --extra_src genlab_v7.py \
    --extra_ds ahmedberatozer/casmi26-v3-models,ahmedberatozer/casmi26-v4b-models,ahmedberatozer/casmi26-dreamsfp-d2,ahmedberatozer/casmi26-sim1x-oof \
    --kernel_sources rhrhrhrhrh/enveda-exp002-dreams-ssl-ckpt,rhrhrhrhrh/enveda-exp002-dfp-v2-r3h,rhrhrhrhrh/enveda-exp002-dfp-v2-r3x,rhrhrhrhrh/enveda-exp002-swaplib \
    --out EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-v7labx-s$s >/dev/null || { say "build failed s$s"; exit 4; }
  if needs_push_dir bash scripts/kg_rhrh.sh EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-v7labx-s$s; then
    for i in $(seq 1 60); do
      o=$(bash scripts/kg_rhrh.sh kernels push -p EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-v7labx-s$s 2>&1 | tail -1)
      case "$o" in *successfully*) say "pushed lab s$s"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused (s$s): $o"
      sleep 600
    done
  else say "restart guard: lab s$s already pushed"; fi
done
for s in 0 1 2; do
  bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-v7labx-s$s reports/val/v7labx-s$s rhrh > tmp/chains/v7labx_fetch_s$s.log 2>&1
done
r=$(.venv/Scripts/python.exe - <<'PY'
import glob, json
import numpy as np, pandas as pd
fs = sorted(glob.glob('reports/val/v7labx-s*/dfp_out/v7lab_*.parquet'))
R = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
g = R[(R.U_gen == 1) & (R.rank_r1i >= 1) & (R.rank_x2 >= 1)]
d = (1.0 / g.rank_x2 - 1.0 / g.rank_r1i).values
rng = np.random.default_rng(1)
bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
lo, hi = float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))
out = dict(shards=len(fs), queries=len(R), recovered=len(g), mean_rr_diff=round(float(d.mean()), 4), ci90=[round(lo, 4), round(hi, 4)],
           part2_pass=bool(lo > 0),
           by_fold={fo: dict(n=int(len(x)), mrr_r3h=round(float((1 / x.rank_r1i).mean()), 4), mrr_r3x=round(float((1 / x.rank_x2).mean()), 4))
                    for fo, x in g.groupby('fold')})
p1 = json.load(open('reports/val/dfp_v2_r3x_vs_r3h.json'))
out['part1_pass'] = p1.get('part1_pass'); out['recipe_adopted'] = bool(out['part1_pass'] and out['part2_pass'])
json.dump(out, open('reports/val/dfp_v2_r3x_lab.json', 'w'), indent=1)
print(json.dumps(out))
PY
)
say "part 2 (D-2026-10-24-17): $r"
