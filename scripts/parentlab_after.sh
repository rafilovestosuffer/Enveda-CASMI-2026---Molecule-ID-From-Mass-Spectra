#!/usr/bin/env bash
# D-2026-10-24-21: lab v9 (parent selectors) on k4 CPU, 3 shards: push (guarded), wait, fetch small outputs, merge and apply
# the pre-registered rule -> reports/val/parentlab.json. Never queues or submits. Supervisor-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) parentlab: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
for s in 0 1 2; do
  KD=EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-parentlab-s$s
  if needs_push_dir bash scripts/kg_k4.sh "$KD"; then
    for i in $(seq 1 60); do
      o=$(bash scripts/kg_k4.sh kernels push -p "$KD" 2>&1 | tail -1)
      case "$o" in *successfully*) say "pushed s$s"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused (s$s): $o"
      sleep 600
    done
  else say "restart guard: s$s already pushed"; fi
done
for s in 0 1 2; do
  bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-parentlab-s$s reports/val/parentlab-s$s k4 > tmp/chains/parentlab_fetch_s$s.log 2>&1
done
r=$(.venv/Scripts/python.exe - <<'PY'
import glob, json
import numpy as np, pandas as pd
fs = sorted(glob.glob('reports/val/parentlab-s*/dfp_out/parentlab_*.parquet'))
R = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
def mrr(col):
    r = R[col]; return float(np.where(r >= 1, 1.0 / r.clip(lower=1), 0.0).mean())
out = dict(shards=len(fs), queries=len(R))
for k in ('SPEC', 'FP', 'UNION', 'ORC'):
    out[k] = dict(recall=round(float(R[f'{k}_gen'].mean()), 4), mrr=round(mrr(f'{k}_rank'), 4), rank1=int((R[f'{k}_rank'] == 1).sum()),
                  n_mean=round(float(R[f'{k}_n'].mean()), 1))
out['gain_union_pts'] = round(100 * (out['UNION']['recall'] - out['SPEC']['recall']), 2)
out['fp_parents_adopted'] = bool(out['gain_union_pts'] >= 5.0 and out['UNION']['mrr'] >= out['SPEC']['mrr'])
json.dump(out, open('reports/val/parentlab.json', 'w'), indent=1)
print(json.dumps(out))
PY
)
say "reading (D-2026-10-24-21): $r"
