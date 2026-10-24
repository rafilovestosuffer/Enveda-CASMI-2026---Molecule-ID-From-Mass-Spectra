#!/usr/bin/env bash
# D-2026-10-23-04: ens2 (r2b + r2c) failed D-2026-10-23-01 (3) on 23 Oct (+0.0010 [-0.0019, +0.0037]), so ens4 is
# evaluated ONCE: after r2f / r2g are read (r2fg_wait.sh writes reports/val/dfp_v2_r2{f,g}_rule.json), the members
# that pass rule (i) join r2b s18000 + r2c s18000 in a CPU eval_ens kernel on Rafi's account; ens_rule.py applies rule (3)
# vs r2b -> reports/val/dfp_ens4_rule.json. No new member -> nothing is run. Never queues or submits. Launch detached
# like chains_up.sh; relaunch after a reboot if that file does not exist (check `kernels status` before re-pushing).
set -u
cd "$(dirname "$0")/.." || exit 1
source scripts/lib_restart.sh
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) ens4: $*" | tee -a "$LOG"; }
for i in $(seq 1 2160); do
  [ -s reports/val/dfp_v2_r2f_rule.json ] && [ -s reports/val/dfp_v2_r2g_rule.json ] && break
  sleep 120
done
M=$(.venv/Scripts/python.exe - <<'PY'
import json, os
out = []
for s in ('r2f', 'r2g'):
    p = f'reports/val/dfp_v2_{s}_rule.json'
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    st = d.get('in_kernel_best_step')
    if d.get('pass_i') and st:
        out.append(f'dfp_v2_{s}.pt' if int(st) == 24000 else f'dfp_v2_{s}_s{int(st)}.pt')
print(' '.join(out))
PY
)
[ -n "$M" ] || { say "no r2f / r2g member passed rule (i): ens4 not run"; exit 0; }
say "members beyond r2b + r2c: $M"
.venv/Scripts/python.exe - $M <<'PY'
import json, sys
ens = ['__FIND__dfp_v2_r2b_s18000.pt', '__FIND__dfp_v2_r2c_s18000.pt'] + ['__FIND__' + m for m in sys.argv[1:]]
ph = [{"name": "dfp_v2_ens4", "device": "cpu", "workers": 1, "eval_extra": True, "fourier": "exact", "eval_ens": ens,
       "baselines": {"A": "__FIND__casmi26-v3-models/fpnet_0.pt", "B": "__FIND__casmi26-v3-models/fpnet_1.pt"}}]
json.dump(ph, open('EXP/EXP002/dreamsfp/phases_ens4.json', 'w'), indent=1)
print(json.dumps(ph))
PY
.venv/Scripts/python.exe EXP/EXP002/dreamsfp/build_kernel.py --slug enveda-exp002-dfp-ev-ens4 --owner rafiurrahman01 \
  --phases EXP/EXP002/dreamsfp/phases_ens4.json --cpu --no_internet --extra_ds ahmedberatozer/casmi26-v3-models \
  --kernel_sources rafiurrahman01/enveda-exp002-dfp-v2-r2b,rafiurrahman01/enveda-exp002-dfp-v2-r2c,rafiurrahman01/enveda-exp002-dfp-v2-r2fg,rafiurrahman01/enveda-exp002-dreams-ssl-ckpt \
  >/dev/null || { say "build failed"; exit 4; }
if needs_push_dir kaggle EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-ev-ens4; then   # restart guard (D-2026-10-24-13)
  for i in $(seq 1 60); do
    o=$(kaggle kernels push -p EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-ev-ens4 2>&1 | tail -1)
    case "$o" in *successfully*) say "pushed enveda-exp002-dfp-ev-ens4"; break ;; esac
    [ $((i % 6)) = 1 ] && say "push refused: $o"
    sleep 600
  done
else echo "$(date -u +%FT%TZ) restart guard: EXP/EXP002/dreamsfp/kernels/enveda-exp002-dfp-ev-ens4 already has a running / queued / complete version, not re-pushed" >> reports/post_reset_push.log; fi
bash scripts/dfp_wait.sh rafiurrahman01/enveda-exp002-dfp-ev-ens4 reports/val/dfp-ev-ens4 > tmp/chains/ens4_fetch.log 2>&1
r=$(.venv/Scripts/python.exe EXP/EXP002/dreamsfp/ens_rule.py --dir reports/val/dfp-ev-ens4/dfp_out --name dfp_v2_ens4 \
    --out reports/val/dfp_ens4_rule.json 2>&1 | tail -6 | tr '\n' ' ')
say "reading (D-2026-10-23-04): $r"
