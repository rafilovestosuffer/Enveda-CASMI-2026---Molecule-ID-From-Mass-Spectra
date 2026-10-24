#!/usr/bin/env bash
# D-2026-10-24-27: wait for r3hk (k4 TPU, hard-negative recipe seed 16), then its CPU evaluation on k4 (internet on: the
# launcher fetches the DreaMS SSL checkpoint) and the same reading as r3hp (D-2026-10-23-01 (3) vs r2b CPU s18000).
# Never queues or submits. Supervisor-managed.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) r3hk: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-dfp-v2-r3hk reports/val/dfp-v2-r3hk k4 > tmp/chains/r3hk_fetch.log 2>&1
CK=$(.venv/Scripts/python.exe -c "
import json
st = int(json.load(open('reports/val/dfp-v2-r3hk/dfp_out/dfp_v2_r3hk_ev_summary.json')).get('best_step') or 0)
print('' if not st else ('dfp_v2_r3hk.pt' if st == 24000 else f'dfp_v2_r3hk_s{st}.pt'))" 2>/dev/null)
[ -n "$CK" ] || { say "no in-kernel best step (run failed?): stop"; exit 4; }
say "in-kernel snapshot $CK; CPU evaluation vs r2b CPU s18000 (D-2026-10-23-01 (3))"
.venv/Scripts/python.exe - "$CK" <<'PY'
import json, sys
ph = [{"name": "dfp_v2_r3hk_cpu", "device": "cpu", "workers": 1, "eval_extra": True, "fourier": "exact",
       "eval_ckpt": "__FIND__" + sys.argv[1],
       "baselines": {"A": "__FIND__casmi26-v3-models/fpnet_0.pt", "B": "__FIND__casmi26-v3-models/fpnet_1.pt"}}]
json.dump(ph, open('EXP/EXP002/dreamsfp/phases_ev_r3hk_cpu.json', 'w'), indent=1)
PY
.venv/Scripts/python.exe EXP/EXP002/dreamsfp/build_kernel.py --slug enveda-exp002-dfp-ev-r3hk-cpu --owner shahedtheboss \
  --phases EXP/EXP002/dreamsfp/phases_ev_r3hk_cpu.json --cpu --extra_ds ahmedberatozer/casmi26-v3-models \
  --kernel_sources shahedtheboss/enveda-exp002-dfp-v2-r3hk --out EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-dfp-ev-r3hk-cpu >> tmp/chains/r3hk_fetch.log 2>&1
if needs_push_dir bash scripts/kg_k4.sh EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-dfp-ev-r3hk-cpu; then
  for i in $(seq 1 60); do
    r=$(bash scripts/kg_k4.sh kernels push -p EXP/EXP002/dreamsfp/kernels/k4-enveda-exp002-dfp-ev-r3hk-cpu 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed enveda-exp002-dfp-ev-r3hk-cpu (k4 CPU)"; break ;; esac
    [ $((i % 6)) = 1 ] && say "eval push refused: $r"
    sleep 600
  done
else say "restart guard: eval kernel already pushed"; fi
bash scripts/dfp_wait.sh shahedtheboss/enveda-exp002-dfp-ev-r3hk-cpu reports/val/dfp-ev-r3hk-cpu k4 >> tmp/chains/r3hk_fetch.log 2>&1
R=$(.venv/Scripts/python.exe EXP/EXP002/dreamsfp/ens_rule.py --dir reports/val/dfp-ev-r3hk-cpu/dfp_out --name dfp_v2_r3hk_cpu \
      --out reports/val/dfp_r3hk_rule.json 2>&1 | tail -1)
say "r3hk vs r2b (D-2026-10-23-01 (3): CI90 low > 0 and no clean set < -0.005 -> may replace r2b in NEW children): $R"
