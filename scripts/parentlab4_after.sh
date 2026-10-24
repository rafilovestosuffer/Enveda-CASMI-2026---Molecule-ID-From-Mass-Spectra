#!/usr/bin/env bash
# D-2026-10-24-28: wait for the LISTWISE MS2DeepScore fine-tune (k4 GPU, shahedtheboss/enveda-exp002-ms2ds-ftr-full), apply reading
# (1) (held-out retrieval best-of-6 Tanimoto +0.03 AND top-1 +0.01 over pretrained); if it passes, run lab v11r (genlab_parents2.py
# with the fine-tuned embeddings in the MS2 slot, 3 k4 CPU shards) and apply reading (2) (SPEC rank-1 reproduces lab v10's 80 +- 1;
# MS2U rank-1 >= 85 + 3 AND top-3 >= 108 + 5, i.e. vs lab v10's public-model MS2U) -> reports/val/parentlab4.json. Never queues
# or submits. Supervisor-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) parentlab4: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-ms2ds-ftr-full reports/val/ms2ds-ftr-full k4 > tmp/chains/parentlab4_ft.log 2>&1
g=$(.venv/Scripts/python.exe - <<'PY'
import json, glob
fs = glob.glob('reports/val/ms2ds-ftr-full/**/ms2ds_ft_log.json', recursive=True)
if not fs:
    print('NOLOG'); raise SystemExit
h = json.load(open(fs[0]))['history']
a, b = h[0], h[-1]
d6 = round(b['retrieval_best6_tan'] - a['retrieval_best6_tan'], 4); d1 = round(b['retrieval_top1_tan'] - a['retrieval_top1_tan'], 4)
ok = d6 >= 0.03 and d1 >= 0.01   # D-2026-10-24-28 (listwise objective: RMSE not gated)
out = dict(pretrained=dict(rmse=a['rmse'], best6=a['retrieval_best6_tan'], top1=a['retrieval_top1_tan']),
           finetuned=dict(tag=b['tag'], rmse=b['rmse'], best6=b['retrieval_best6_tan'], top1=b['retrieval_top1_tan']),
           d_best6=d6, d_top1=d1, gate_pass=ok)
json.dump(out, open('reports/val/ms2ds_ftr_gate.json', 'w'), indent=1)
print(('PASS ' if ok else 'FAIL ') + json.dumps(out))
PY
)
say "fine-tune reading (1): $g"
case "$g" in PASS*) ;; *) say "no lab v11 (reading 1 not passed)"; exit 0 ;; esac
for s in 0 1 2; do
  KD=EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-parentlab4-s$s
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
  bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-parentlab4-s$s reports/val/parentlab4-s$s k4 > tmp/chains/parentlab4_fetch_s$s.log 2>&1
done
r=$(.venv/Scripts/python.exe - <<'PY'
import glob, json
import numpy as np, pandas as pd
fs = sorted(glob.glob('reports/val/parentlab4-s*/dfp_out/parentlab2_*.parquet'))
R = pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)
def mrr(col):
    r = R[col]; return float(np.where(r >= 1, 1.0 / r.clip(lower=1), 0.0).mean())
out = dict(shards=len(fs), queries=len(R), note='MS2 / MS2U = fine-tuned MS2DeepScore parents (D-2026-10-24-28)')
for k in ('SPEC', 'FPT', 'FPD', 'MS2', 'MS2U', 'ORC'):
    r = R[f'{k}_rank']
    out[k] = dict(recall=round(float(R[f'{k}_gen'].mean()), 4), mrr=round(mrr(f'{k}_rank'), 4), rank1=int((r == 1).sum()),
                  top3=int(((r >= 1) & (r <= 3)).sum()), n_mean=round(float(R[f'{k}_n'].mean()), 1),
                  orc_hits_mean=round(float(R[f'{k}_orc_hits'].mean()), 3), best_tan_median=round(float(R[f'{k}_best_tan'].median()), 3))
out['spec_reproduces_lab_v10'] = bool(abs(out['SPEC']['rank1'] - 80) <= 1)
out['ft_parents_adopted'] = bool(out['spec_reproduces_lab_v10'] and out['MS2U']['rank1'] >= 85 + 3 and out['MS2U']['top3'] >= 108 + 5)   # vs lab v10's public-model MS2U
json.dump(out, open('reports/val/parentlab4.json', 'w'), indent=1)
print(json.dumps(out))
PY
)
say "reading (2) (D-2026-10-24-28): $r"
