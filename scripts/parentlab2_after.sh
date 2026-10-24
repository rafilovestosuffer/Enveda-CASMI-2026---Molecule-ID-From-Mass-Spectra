#!/usr/bin/env bash
# D-2026-10-24-22: lab v10 (learned spectral similarity as the class-3 parent selector). Stage 1 = MS2DeepScore embeddings
# (rhrh GPU, enveda-exp002-ms2ds-embed); stage 2 = 3 rhrh CPU shards of genlab_parents2.py. Push (guarded), wait, fetch
# small outputs, merge and apply the pre-registered rule -> reports/val/parentlab2.json. Never queues or submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) parentlab2: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-ms2ds-embed reports/val/ms2ds-embed rhrh > tmp/chains/parentlab2_stage1.log 2>&1
s=$(bash scripts/kg_rhrh.sh kernels status rhrhrhrhrh/enveda-exp002-ms2ds-embed 2>&1 | tail -1)
case "$s" in *COMPLETE*) say "stage 1 complete: $(cat reports/val/ms2ds-embed/dfp_out/ms2ds_info.json 2>/dev/null | tr -d '\n ' | cut -c1-300)" ;;
  *) say "stage 1 not complete ($s): stop, no stage 2"; exit 3 ;; esac
for s in 0 1 2; do
  KD=EXP/EXP002/dreamsfp/kernels/rhrh-enveda-exp002-parentlab2-s$s
  if needs_push_dir bash scripts/kg_rhrh.sh "$KD"; then
    for i in $(seq 1 60); do
      o=$(bash scripts/kg_rhrh.sh kernels push -p "$KD" 2>&1 | tail -1)
      case "$o" in *successfully*) say "pushed s$s"; break ;; esac
      [ $((i % 6)) = 1 ] && say "push refused (s$s): $o"
      sleep 600
    done
  else say "restart guard: s$s already pushed"; fi
done
for s in 0 1 2; do
  bash scripts/dfp_wait.sh rhrhrhrhrh/enveda-exp002-parentlab2-s$s reports/val/parentlab2-s$s rhrh > tmp/chains/parentlab2_fetch_s$s.log 2>&1
done
r=$(.venv/Scripts/python.exe - <<'PY'
import glob, json
import numpy as np, pandas as pd
fs = sorted(glob.glob('reports/val/parentlab2-s*/dfp_out/parentlab2_*.parquet'))
R = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
def mrr(col):
    r = R[col]; return float(np.where(r >= 1, 1.0 / r.clip(lower=1), 0.0).mean())
out = dict(shards=len(fs), queries=len(R))
for k in ('SPEC', 'FPT', 'FPD', 'MS2', 'MS2U', 'ORC'):
    out[k] = dict(recall=round(float(R[f'{k}_gen'].mean()), 4), mrr=round(mrr(f'{k}_rank'), 4), rank1=int((R[f'{k}_rank'] == 1).sum()),
                  n_mean=round(float(R[f'{k}_n'].mean()), 1), orc_hits_mean=round(float(R[f'{k}_orc_hits'].mean()), 3),
                  best_tan_median=round(float(R[f'{k}_best_tan'].median()), 3))
out['gain_ms2u_pts'] = round(100 * (out['MS2U']['recall'] - out['SPEC']['recall']), 2)
out['gain_ms2_alone_pts'] = round(100 * (out['MS2']['recall'] - out['SPEC']['recall']), 2)
out['ms2_parents_adopted'] = bool(out['gain_ms2u_pts'] >= 5.0 and out['MS2U']['mrr'] >= out['SPEC']['mrr'])
json.dump(out, open('reports/val/parentlab2.json', 'w'), indent=1)
print(json.dumps(out))
PY
)
say "reading (D-2026-10-24-22): $r"
