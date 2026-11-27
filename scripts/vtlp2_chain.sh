#!/usr/bin/env bash
# vtlp2 chain (27 Nov 2026, D-2026-11-27-11): our tier prior v2 end to end, restart-safe.
#   1. wait for the 8 stage-A2 route shards (gpu tool runs vtlp-route-s8-1127-0755-s0..7), pulling every 5 min
#   2. assemble their routes / pos / par files + pool_h.npy into E:/runs/enveda-vtlp/_dataset_routes
#   3. create the private dataset rafiurrahman01/enveda-vtlp-routes (account 1) and wait until it is ready
#   4. run stage B2 (EXP/EXP002/vtlp/job_train2.yaml) on account 1 through the gpu tool; wait; pull
#   5. gates G1-G3 (pre-registered) -> reports/val/c124/b2_gates.json; stop if any fails
#   6. build child-124 (build_c124_ownlp2.py: child-119 + the v2 prior kernel + its knots)
#   7. after 28 Nov 00:05 UTC (account-1 GPU reset) push child-124 with the official CLI, then hand over to
#      genchild_chain_wt.sh (waits for the commit, checks the lists against child-116's commit output, queues). Never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:/bin:/mingw64/bin:$PATH"
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/keep-working-gold-6615bf
RWT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/research-score-improvement-915e07
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
GPU=/c/Users/Rafi/tools/gpu.cmd
R=E:/runs/enveda-vtlp
A2=vtlp-route-s8-1127-0755
DS=$R/_dataset_routes
DSID=rafiurrahman01/enveda-vtlp-routes
SLUG=enveda-exp002-c124-ownlp2
VAL=$WT/reports/val/c124
LOG=reports/post_reset_push.log
mkdir -p "$VAL"
say() { echo "$(date -u +%FT%TZ) vtlp2: $*" | tee -a "$LOG"; }
st_of() { grep -o '"status": "[a-z]*"' "$1/run.json" 2>/dev/null | head -1 | sed 's/.*: "//; s/"//'; }

# ---- 1. route shards
n=0
for i in $(seq 1 120); do
  n=0; bad=""
  for k in 0 1 2 3 4 5 6 7; do
    d=$R/$A2-s$k
    [ -s "$d/outputs/routes$k.npz" ] && [ -s "$d/outputs/par$k.npz" ] && n=$((n + 1))
    case "$(st_of "$d")" in error|cancelled|lost) bad="$bad s$k" ;; esac
  done
  [ $n -eq 8 ] && break
  [ -n "$bad" ] && { say "route shard(s) failed:$bad"; exit 3; }
  timeout 1800 $GPU pull > /dev/null 2>&1
  sleep 300
done
[ $n -eq 8 ] || { say "route shards not done after 10 h ($n/8)"; exit 2; }
say "8/8 route shards downloaded"

# ---- 2. dataset folder
mkdir -p "$DS"
for k in 0 1 2 3 4 5 6 7; do
  for f in routes pos par; do cp -u "$R/$A2-s$k/outputs/$f$k.npz" "$DS/"; done
done
cp -u "$R/$A2-s0/outputs/pool_h.npy" "$DS/"
cat > "$DS/dataset-metadata.json" <<'EOF'
{
  "title": "enveda-vtlp-routes",
  "id": "rafiurrahman01/enveda-vtlp-routes",
  "licenses": [{"name": "CC-BY-NC-SA-4.0"}],
  "description": "Stage A2 outputs of our own virtual-tier prior v2 (code: EXP/EXP002/vtlp/vtlp_route_shard.py, D-2026-11-27-11). routes*.npz: every distinct (vt0 row, pool parent row, transform index) route of the one-step derive.py enumeration that reproduces ishankarnick/casmi26-vt0; pos*.npz: (parent, transform, product hash) for products that are pool structures (ahmedberatozer/casmi26-v2-pool, CC BY-NC-SA 4.0); par*.npz: per-parent product counts; pool_h.npy: hash of each pool row's canonical SMILES."
}
EOF
ls "$DS"/routes*.npz | wc -l | grep -q '^8$' || { say "dataset folder incomplete"; exit 4; }

# ---- 3. private dataset on account 1
dstat() { timeout 120 kaggle datasets status "$DSID" 2>&1 | grep -v -i "warning" | tail -1; }
s=$(dstat)
case "$s" in
  *ready*) say "dataset exists: $s" ;;
  *) say "creating $DSID ($(du -sh "$DS" | cut -f1))"
     # kaggle 2.2.4 builds its upload temp-file name from the folder path: an absolute E:/ path breaks it, so run inside
     (cd "$DS" && timeout 7200 kaggle datasets create -p . -q) >> "tmp/chains/vtlp2_upload.log" 2>&1
     say "create rc=$? $(tail -1 tmp/chains/vtlp2_upload.log)" ;;
esac
for i in $(seq 1 60); do s=$(dstat); case "$s" in *ready*) break ;; esac; sleep 60; done
case "$s" in *ready*) say "dataset ready" ;; *) say "dataset not ready: $s"; exit 5 ;; esac

# ---- 4. stage B2 on account 1
b2() { ls -d $R/vtlp-train2-* 2>/dev/null | tail -1; }
B=$(b2)
if [ -z "$B" ] || [ "$(st_of "$B")" = "error" ] || [ "$(st_of "$B")" = "cancelled" ]; then
  for i in $(seq 1 36); do
    out=$(cd "$WT/EXP/EXP002/vtlp" && timeout 1200 $GPU run job_train2.yaml --account 1 2>&1 | tail -5)
    echo "$out" >> tmp/chains/vtlp2_b2launch.log
    case "$out" in *STARTED*) break ;; esac
    rm -rf "$(b2)" 2>/dev/null     # a refused push leaves an empty run folder
    sleep 300
  done
  B=$(b2)
fi
[ -n "$B" ] && [ -s "$B/run.json" ] || { say "stage B2 never started"; exit 6; }
say "stage B2 run $B ($(st_of "$B"))"
for i in $(seq 1 150); do
  case "$(st_of "$B")" in complete) break ;; error|cancelled|lost) say "stage B2 $(st_of "$B")"; exit 7 ;; esac
  sleep 240
  timeout 1800 $GPU pull > /dev/null 2>&1
done
[ -s "$B/outputs/metrics.json" ] && [ -s "$B/outputs/qmap.json" ] || { say "stage B2 outputs missing"; exit 8; }
KB=$(grep -o '"kernel": "[^"]*"' "$B/run.json" | sed 's/.*: "//; s/"//')

# ---- 5. gates (D-2026-11-27-11)
g=$($PY - "$B/outputs/metrics.json" "$VAL/b2_gates.json" <<'EOF'
import json, sys
m = json.load(open(sys.argv[1]))
g = dict(oof_auc=m.get('oof_auc'), window_spearman=m.get('corr_e1_window_spearman_median'),
         top10_overlap=m.get('e1_window_top10_overlap_mean'), qmap_win_top_shift_s=m.get('qmap_win_top_shift_s'),
         G1=bool(m.get('oof_auc', 1) <= 0.995), G2=bool(m.get('oof_auc', 0) >= 0.9537),
         G3=bool((m.get('corr_e1_window_spearman_median') or 0) >= 0.75))
g['pass'] = g['G1'] and g['G2'] and g['G3']
json.dump(g, open(sys.argv[2], 'w'), indent=1)
print(('PASS ' if g['pass'] else 'FAIL ') + json.dumps(g))
EOF
)
say "gates: $g"
case "$g" in PASS*) ;; *) say "child-124 not built"; exit 9 ;; esac

# ---- 6. build child-124
cp "$B/outputs/qmap.json" "$VAL/qmap_v2.json"
$PY "$WT/EXP/EXP002/kernels/build_c124_ownlp2.py" --qmap "$VAL/qmap_v2.json" --lp-kernel "$KB" >> tmp/chains/vtlp2.log 2>&1 \
  || { say "child-124 build failed"; exit 10; }
KD=$WT/EXP/EXP002/kernels/$SLUG
say "child-124 built ($KB)"

# ---- 7. push after the account-1 GPU reset, then the standard check-and-queue chain
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611280005 ]; do sleep 300; done
if ! timeout 120 kaggle kernels status "rafiurrahman01/$SLUG" 2>&1 | grep -q "has status"; then
  for i in $(seq 1 24); do
    out=$(timeout 600 kaggle kernels push -p "$KD" 2>&1 | tail -2)
    say "push: $out"
    case "$out" in *"successfully pushed"*|*"Kernel version"*) break ;; esac
    sleep 600
  done
fi
exec bash "$RWT/scripts/genchild_chain_wt.sh" "$SLUG" "$RWT/reports/val/g116" c124 g2m "$WT" 1
