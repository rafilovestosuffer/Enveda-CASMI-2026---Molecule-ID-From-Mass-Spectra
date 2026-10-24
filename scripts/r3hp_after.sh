#!/usr/bin/env bash
# D-2026-10-23-07 / -10: when both hard-negative part-2 readings exist, push the production hard-negative run r3hp (r2b's seed
# 13, 24k steps, hard_k 16 / hard_m 32; EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r3hp) on Rafi's TPU ONLY if the
# recipe was adopted (dfp_v2_r3h_lab.json recipe_adopted AND dfp_v2_r3he_lab.json replicate_agrees), then fetch its small
# outputs (never .pt). r3hp replaces r2b only by D-2026-10-23-01 (3) vs r2b, read by hand. Never queues or submits.
# Launched by Task Scheduler (task EnvedaR3hp); relaunch after a reboot if no "r3hp:" pushed / not-run line exists.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) r3hp: $*" | tee -a "$LOG"; }
A=reports/val/dfp_v2_r3h_lab.json; B=reports/val/dfp_v2_r3he_lab.json
for i in $(seq 1 720); do [ -s "$A" ] && [ -s "$B" ] && break; sleep 120; done
[ -s "$A" ] && [ -s "$B" ] || { say "part-2 readings missing after 24 h: r3hp not run"; exit 3; }
G=$(.venv/Scripts/python.exe -c "
import json
a = json.load(open('$A')); b = json.load(open('$B'))
print('GO' if a.get('recipe_adopted') and b.get('replicate_agrees') else 'NO', a.get('mean_rr_diff'), a.get('ci90'), b.get('mean_rr_diff'))")
say "hard-negative recipe (r3h part 2 mean_rr_diff / ci90, r3h-e mean_rr_diff): $G"
case "$G" in GO*) ;; *) say "recipe not adopted: r3hp not run"; exit 0 ;; esac
if needs_push_dir kaggle EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r3hp; then   # restart guard (D-2026-10-24-13)
  for i in $(seq 1 60); do
    r=$(kaggle kernels push -p EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r3hp 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed enveda-exp002-dfp-v2-r3hp (Rafi TPU)"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $r"
    sleep 600
  done
else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-v2-r3hp already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-v2-r3hp reports/val/dfp-v2-r3hp rafi > tmp/chains/r3hp_fetch.log 2>&1
CK=$(.venv/Scripts/python.exe -c "
import json
st = int(json.load(open('reports/val/dfp-v2-r3hp/dfp_out/dfp_v2_r3hp_ev_summary.json')).get('best_step') or 0)
print('' if not st else ('dfp_v2_r3hp.pt' if st == 24000 else f'dfp_v2_r3hp_s{st}.pt'))" 2>/dev/null)
[ -n "$CK" ] || { say "r3hp: no in-kernel best step (run failed?): stop"; exit 4; }
say "r3hp in-kernel snapshot $CK; CPU evaluation vs r2b CPU s18000 (D-2026-10-23-01 (3))"
.venv/Scripts/python.exe - "$CK" <<'PY'
import json, sys
ph = [{"name": "dfp_v2_r3hp_cpu", "device": "cpu", "workers": 1, "eval_extra": True, "fourier": "exact",
       "eval_ckpt": "__FIND__" + sys.argv[1],
       "baselines": {"A": "__FIND__casmi26-v3-models/fpnet_0.pt", "B": "__FIND__casmi26-v3-models/fpnet_1.pt"}}]
json.dump(ph, open('EXP/EXP002/dreamsfp/phases_ev_r3hp_cpu.json', 'w'), indent=1)
PY
.venv/Scripts/python.exe EXP/EXP002/dreamsfp/build_kernel.py --slug enveda-exp002-dfp-ev-r3hp-cpu --owner rafiurrahman01 \
  --phases EXP/EXP002/dreamsfp/phases_ev_r3hp_cpu.json --cpu --no_internet --extra_ds ahmedberatozer/casmi26-v3-models \
  --kernel_sources rafiurrahman01/enveda-exp002-dfp-v2-r3hp,rafiurrahman01/enveda-exp002-dreams-ssl-ckpt >> tmp/chains/r3hp_fetch.log 2>&1
if needs_push_dir kaggle EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-ev-r3hp-cpu; then   # restart guard (D-2026-10-24-13)
  for i in $(seq 1 60); do
    r=$(kaggle kernels push -p EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-ev-r3hp-cpu 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed enveda-exp002-dfp-ev-r3hp-cpu (Rafi CPU)"; break ;; esac
    [ $((i % 6)) = 1 ] && say "eval push refused: $r"
    sleep 600
  done
else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-ev-r3hp-cpu already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-ev-r3hp-cpu reports/val/dfp-ev-r3hp-cpu rafi >> tmp/chains/r3hp_fetch.log 2>&1
R=$(.venv/Scripts/python.exe EXP/EXP002/dreamsfp/ens_rule.py --dir reports/val/dfp-ev-r3hp-cpu/dfp_out --name dfp_v2_r3hp_cpu \
      --out reports/val/dfp_r3hp_rule.json 2>&1 | tail -1)
say "r3hp vs r2b (D-2026-10-23-01 (3): CI90 low > 0 and no clean set < -0.005 -> r3hp replaces r2b in NEW children only): $R"
