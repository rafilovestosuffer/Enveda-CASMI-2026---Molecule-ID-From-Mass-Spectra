#!/usr/bin/env bash
# D-2026-10-31-11: expA184 after the S2(iii) lift. Follow train-s2 on k4; if its verdict is PASS or a provenance-only
# KILL, read the line's GPU-h from k4 session accounting (k4 ran nothing but this line since the 31 Oct reset), regenerate
# the eval kernel with --line-gpu-hours and push it (eval_nis --lift-s2iii, strict check C), follow it and fetch
# eval_expA184.json. Restart-safe; never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) nis3: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
K=shahedtheboss; KD=EXP/EXP002/nis/kernels; OUT=reports/val/nis
status() { bash scripts/kg_k4.sh kernels status "$K/$1" 2>&1 | grep -v -i outdated | tail -1 | sed 's/.*status "//; s/"$//'; }
follow() { local s; while true; do s=$(status "$1"); case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) echo "$s"; return 0 ;; esac; sleep 600; done; }
fetch() { mkdir -p "$OUT/$1"; bash scripts/kg_k4.sh kernels output "$K/$1" -p "$OUT/$1" \
          --file-pattern '(verdict|metrics|manifest_sha256|freeze|eval_expA184)\.json$|\.log$' -o > /dev/null 2>&1; }
s=$(follow enveda-exp184-train-s2); fetch enveda-exp184-train-s2
V=$(find $OUT/enveda-exp184-train-s2 -path '*fragx*' -name verdict.json | head -1)
say "S2 seed 2: $s; $(tr -d '\n' < "${V:-/dev/null}" | grep -o '"dev_top1": [0-9.]*\|"verdict": "[A-Z]*"\|"kills": \[[^]]*\]' | tr '\n' ' ')"
[ -n "$V" ] || { say "seed 2 has no verdict.json: stop"; exit 1; }
.venv/Scripts/python.exe -c "
import json,sys; v=json.load(open(sys.argv[1]))
sys.exit(0 if v['verdict']=='PASS' or (v['kills'] and all(k.startswith('provenance shift') for k in v['kills'])) else 1)" "$V" \
  || { say "seed 2 has a non-provenance kill: S3 not run"; exit 0; }
if ! status enveda-exp184-eval | grep -q -E 'RUNNING|QUEUED|COMPLETE'; then
  H=$(bash scripts/kg_k4.sh --py scripts/gpu_quota.py 2>/dev/null | grep '^gpu_quota HOURS' | awk '{print $4}')
  [ -n "$H" ] || { say "k4 GPU-h lookup failed: eval not pushed"; exit 1; }
  NIS_PILOT=enveda-exp184-s1-pilot .venv/Scripts/python.exe EXP/EXP002/nis/build_kernels.py --line-gpu-hours "$H" > /dev/null \
    || { say "build_kernels failed"; exit 1; }
  for i in $(seq 1 48); do
    r=$(bash scripts/kg_k4.sh kernels push -p "$KD/enveda-exp184-eval" 2>&1 | tail -1)
    case "$r" in *successfully*) say "pushed enveda-exp184-eval (line GPU-h before eval $H)"; break ;; esac
    [ $((i % 6)) = 1 ] && say "eval push refused: $r"; sleep 1800
  done
  case "$r" in *successfully*) ;; *) say "gave up pushing the eval"; exit 1 ;; esac
fi
s=$(follow enveda-exp184-eval); fetch enveda-exp184-eval
E=$(find $OUT/enveda-exp184-eval -name eval_expA184.json | head -1)
say "S3 eval: $s; $(tr -d '\n' < "${E:-/dev/null}" | grep -o '"pass": [a-z]*\|"A_per_seed": {[^}]*}\|"B_pass": [a-z]*\|"C_pass": [a-z]*\|"C_n_dbdrop_mean_d": [-0-9.e]*\|"stop": [^,]*' | tr '\n' ' ')"
