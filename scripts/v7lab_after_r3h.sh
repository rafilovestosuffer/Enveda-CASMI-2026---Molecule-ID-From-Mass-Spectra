#!/usr/bin/env bash
# D-2026-10-23-07 part 2: after r3h's part-1 reading exists, build and push the class-3 ranker lab v7 (genlab_v7.py:
# r2d = C['r1i'] at its in-kernel step 12000, r3h = C['x2'] at its in-kernel step; v5 queries, 3 shards) on the team CPU,
# wait for the shards, and apply the pre-registered paired bootstrap (reciprocal rank r3h - r2d over recovered truths,
# pooled nplib + np, CI90 lower > 0). Never queues or submits. Relaunch after a reboot if
# reports/val/dfp_v2_r3h_lab.json does not exist yet (it re-pushes nothing that already ran: check `kernels status`).
set -u
cd "$(dirname "$0")/.." || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) v7lab: $*" | tee -a "$LOG"; }
J1=reports/val/dfp_v2_r3h_vs_r2d.json
for i in $(seq 1 2160); do [ -s "$J1" ] && break; sleep 120; done
[ -s "$J1" ] || { say "no r3h part-1 reading after 72 h"; exit 3; }
X2=$(.venv/Scripts/python.exe -c "
import json; s = json.load(open('$J1')).get('r3h_best_step')
print('dfp_v2_r3h.pt' if int(s) == 24000 else 'dfp_v2_r3h_s%d.pt' % int(s))")
say "r3h snapshot for the lab: $X2"
for s in 0 1 2; do
  .venv/Scripts/python.exe - "$s" "$X2" <<'PY'
import json, sys
s, x2 = int(sys.argv[1]), sys.argv[2]
ph = [{"name": f"v7lab{s}", "entry": "genlab_v7.py", "device": "cpu", "v4code": "__DIR__casmi26-v4b-models/**/casmi/engine.py",
       "sim1x": "__FIND__sim1x_oof_np_nplib.parquet", "d2": "__FIND__casmi26-dreamsfp-d2/dreamsfp_d2.pt",
       "swaplib": "__FIND__swaplib.parquet", "v3mod": "__DIR__casmi26-v3-models/fpnet_0.pt", "shard": s, "n_shards": 3,
       "out_dir": "/kaggle/working/dfp_out", "r1i": "__FIND__dfp_v2_r2d_s12000.pt", "x2": "__FIND__" + x2}]
json.dump(ph, open(f'EXP/EXP002/dreamsfp/phases_v7lab_{s}.json', 'w'))
PY
  .venv/Scripts/python.exe EXP/EXP002/dreamsfp/build_kernel.py --slug enveda-exp002-v7lab-s$s --owner rhrhrhrhrh \
    --phases EXP/EXP002/dreamsfp/phases_v7lab_$s.json --cpu --extra_src genlab_v7.py \
    --extra_ds ahmedberatozer/casmi26-v3-models,ahmedberatozer/casmi26-v4b-models,ahmedberatozer/casmi26-dreamsfp-d2,ahmedberatozer/casmi26-sim1x-oof \
    --kernel_sources rhrhrhrhrh/enveda-exp002-dreams-ssl-ckpt,rhrhrhrhrh/enveda-exp002-dfp-v2-r2d,rhrhrhrhrh/enveda-exp002-dfp-v2-r3h,rhrhrhrhrh/enveda-exp002-swaplib \
    --out EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-v7lab-s$s >/dev/null || { say "build failed s$s"; exit 4; }
  if needs_push_dir bash scripts/kg_rhrh.sh EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-v7lab-s$s; then   # restart guard (D-2026-10-24-13)
      for i in $(seq 1 60); do
        o=$(bash scripts/kg_rhrh.sh kernels push -p EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-v7lab-s$s 2>&1 | tail -1)
        case "$o" in *successfully*) say "pushed s$s"; break ;; esac
        [ $((i % 6)) = 1 ] && say "push refused (s$s): $o"
        sleep 600
      done
  else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-v7lab-s$s already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
done
for s in 0 1 2; do
  bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-v7lab-s$s reports/val/v7lab-s$s rhrh > tmp/chains/v7lab_fetch_s$s.log 2>&1
done
r=$(.venv/Scripts/python.exe - <<'PY'
import glob, json
import numpy as np, pandas as pd
fs = sorted(glob.glob('reports/val/v7lab-s*/dfp_out/v7lab_*.parquet'))
R = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
g = R[(R.U_gen == 1) & (R.rank_r1i >= 1) & (R.rank_x2 >= 1)]
d = (1.0 / g.rank_x2 - 1.0 / g.rank_r1i).values
rng = np.random.default_rng(1)
bs = d[rng.integers(0, len(d), (10000, len(d)))].mean(1)
lo, hi = float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))
out = dict(shards=len(fs), queries=len(R), recovered=len(g), mean_rr_diff=round(float(d.mean()), 4), ci90=[round(lo, 4), round(hi, 4)],
           part2_pass=bool(lo > 0),
           by_fold={fo: dict(n=int(len(x)), rank1_r2d=round(float((x.rank_r1i == 1).mean()), 3), rank1_r3h=round(float((x.rank_x2 == 1).mean()), 3),
                             mrr_r2d=round(float((1 / x.rank_r1i).mean()), 4), mrr_r3h=round(float((1 / x.rank_x2).mean()), 4))
                    for fo, x in g.groupby('fold')})
p1 = json.load(open('reports/val/dfp_v2_r3h_vs_r2d.json'))
out['part1_pass'] = p1.get('part1_pass'); out['recipe_adopted'] = bool(out['part1_pass'] and out['part2_pass'])
json.dump(out, open('reports/val/dfp_v2_r3h_lab.json', 'w'), indent=1)
print(json.dumps(out))
PY
)
say "r3h reading part 2 (D-2026-10-23-07): $r"
