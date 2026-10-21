#!/usr/bin/env bash
# D-2026-10-21-03 follow-up: once r2b's two-phase TPU kernel output is fetched (r2b_chain.sh -> reports/val/dfp-v2-r2b/),
# take the snapshot its phase 1 selected (best_step / best_path, D-2026-10-20-16 (1) rule inside eval_ckpts) and push
# the NPX PubChem-window replay (rule iii) for exactly that checkpoint on Rafi's CPU; then fetch its outputs.
# Never queues, never submits. Reading (iii) is done by hand: A+B+ours|fp+pop0.25 - A+B|fp+pop0.25 CI90 upper >= 0.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) pcwin_r2b: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
SUM=reports/val/dfp-v2-r2b/dfp_out/dfp_v2_r2b_ev_summary.json
for i in $(seq 1 2880); do [ -s "$SUM" ] && break; [ -e reports/val/dfp-v2-r2b/dfp_out/FAILED_phase1.txt ] && break; sleep 60; done
[ -s "$SUM" ] || { say "no r2b eval summary (phase 1 failed or 48 h passed): CPU eval_ckpt path needed first"; exit 3; }
CK=$(.venv/Scripts/python.exe -c "import json,os; print(os.path.basename(json.load(open('$SUM'))['best_path']))")
say "r2b selected checkpoint $CK"
D=EXP/EXP002/dreamsfp
.venv/Scripts/python.exe -c "
import json
p = json.load(open('$D/phases_pcwin_r1i.json'))
p[0]['name'] = 'pcwin_r2b'; p[0]['ckpt'] = '__FIND__$CK'
json.dump(p, open('$D/phases_pcwin_r2b.json', 'w'))"
(cd $D && ../../../.venv/Scripts/python.exe build_kernel.py --slug enveda-exp002-dfp-pcwin-r2b --owner rafiurrahman01 \
  --phases phases_pcwin_r2b.json --out kernels/enveda-exp002-dfp-pcwin-r2b --cpu \
  --extra_ds ahmedberatozer/casmi26-v3-models,dmitriigluzdov/casmi26-natural-product-panel-benchmark,ahmedberatozer/casmi26-pubchem-tier \
  --kernel_sources rafiurrahman01/enveda-exp002-dfp-v2-r2b --extra_src dfp_pcwin_eval.py) | tee -a "$LOG"
for i in $(seq 1 30); do
  r=$(kaggle kernels push -p $D/kernels/enveda-exp002-dfp-pcwin-r2b 2>&1 | tail -1)
  case "$r" in *successfully*) say "pcwin-r2b pushed"; break ;; esac
  say "pcwin-r2b push refused: $r"; sleep 300
done
sleep 60
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-pcwin-r2b reports/val/dfp-pcwin-r2b
say "pcwin-r2b fetched -> reports/val/dfp-pcwin-r2b/"
