#!/usr/bin/env bash
# D-2026-10-16-06: full-pipeline NPX test of the engine-1 generator config chosen by the pre-registered
# harness/gen_select.py (B by default; C or D if eligible and better; F/G only once the NPX builder supports them),
# after the 17 Oct 00:00 UTC GPU reset, without touching the probe / child chains on Rafi's second slot:
#   00:15 UTC  run gen_select.py on whatever results exist, build the two NPX kernels for its gpu_tag
#   00:25 UTC  push dbdrop on rhrh (after the child-028 smoke frees a slot; retries every 10 min)
#   after the Rafi nospece2 panel completes: push lib on Rafi
#   then download both into reports/val/enveda-exp002-npx-{dbdrop,lib}-<tag>/ and run harness/gen_cfg_study.py <tag>
#   (expA90, report only: no queueing).
# usage: bash scripts/gen_npx_chain.sh        If this laptop restarts, rerun it by hand.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG"; }
cli() { if [ "$1" = rhrh ]; then shift; bash scripts/kg_rhrh.sh "$@"; else shift; kaggle "$@"; fi; }
push() {  # account dir tries
  for i in $(seq 1 "$3"); do
    out=$(cli "$1" kernels push -p "$2" 2>&1 | tail -2 | tr '\n' ' ')
    say "gen-npx push $1 $2: $out"
    case "$out" in *successfully*) return 0 ;; esac
    sleep 600
  done
  return 1
}
wait_done() {  # account owner/slug
  for i in $(seq 1 170); do
    s=$(cli "$1" kernels status "$2" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) return 0 ;; *ERROR*|*CANCEL*) say "gen-npx $2 FAILED: $s"; return 1 ;; esac
    sleep 300
  done
  say "gen-npx $2 not complete after waiting"; return 1
}
fetch() {  # account owner/slug dest
  mkdir -p "$3"
  cli "$1" kernels output "$2" -p "$3" -o >/dev/null 2>&1
  say "gen-npx fetched $2: stage_cache $( [ -s "$3/npx/stage_cache/base.json" ] && echo yes || echo MISSING )"
}
until [ "$(date -u +%s)" -ge "$(date -u -d 2026-10-17T00:15:00Z +%s)" ]; do sleep 60; done
.venv/Scripts/python.exe EXP/EXP002/harness/gen_select.py > reports/val/gen_select.out 2>&1
TAG=$(.venv/Scripts/python.exe -c "import json;print(json.load(open('reports/val/gen_select.json'))['gpu_tag'])" 2>/dev/null)
case "$TAG" in genB|genC|genD|genF|genG) ;; *) say "gen-npx: gen_select gave '$TAG', using genB"; TAG=genB ;; esac
X=${TAG#gen}
say "gen-npx: config $TAG ($(.venv/Scripts/python.exe -c "import json;d=json.load(open('reports/val/gen_select.json'));print('choice', d['choice'], '| ranking', d['ranking'], '| follow_up', d['follow_up'])" 2>/dev/null))"
.venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py dbdrop --full --gencfg="$X" >/dev/null || { say "gen-npx build dbdrop failed"; exit 1; }
.venv/Scripts/python.exe EXP/EXP002/patches/build_npx_kernel.py lib --full --gencfg="$X" >/dev/null || { say "gen-npx build lib failed"; exit 1; }
DB=tmp/npx_dbdrop_${TAG}_rhrh; rm -rf "$DB"; mkdir -p "$DB"
cp "EXP/EXP002/kernels/npx_dbdrop_$TAG/enveda-exp002-npx-dbdrop-$TAG.ipynb" "$DB/"
.venv/Scripts/python.exe - "$TAG" <<'EOF'
import json, sys
tag = sys.argv[1]
m = json.load(open(f"EXP/EXP002/kernels/npx_dbdrop_{tag}/kernel-metadata.json"))
m["id"] = m["id"].replace("rafiurrahman01/", "rhrhrhrhrh/")
m["dataset_sources"] = [d.replace("rafiurrahman01/enveda-glacier-ft", "rhrhrhrhrh/enveda-glacier-ft") for d in m["dataset_sources"]]
assert m["id"] == f"rhrhrhrhrh/enveda-exp002-npx-dbdrop-{tag}" and "rhrhrhrhrh/enveda-glacier-ft" in m["dataset_sources"]
json.dump(m, open(f"tmp/npx_dbdrop_{tag}_rhrh/kernel-metadata.json", "w"), indent=2)
EOF
until [ "$(date -u +%s)" -ge "$(date -u -d 2026-10-17T00:25:00Z +%s)" ]; do sleep 60; done
push rhrh "$DB" 18 || say "gen-npx dbdrop push failed"
wait_done rafi rafiurrahman01/enveda-exp002-npx-nospece2-ccby
push rafi "EXP/EXP002/kernels/npx_lib_$TAG" 24 || say "gen-npx lib push failed"
wait_done rhrh "rhrhrhrhrh/enveda-exp002-npx-dbdrop-$TAG" && fetch rhrh "rhrhrhrhrh/enveda-exp002-npx-dbdrop-$TAG" "reports/val/enveda-exp002-npx-dbdrop-$TAG"
wait_done rafi "rafiurrahman01/enveda-exp002-npx-lib-$TAG" && fetch rafi "rafiurrahman01/enveda-exp002-npx-lib-$TAG" "reports/val/enveda-exp002-npx-lib-$TAG"
.venv/Scripts/python.exe EXP/EXP002/harness/gen_cfg_study.py "$TAG" > "reports/val/gen_cfg_study_$TAG.out" 2>&1
say "gen-npx: gen_cfg_study $TAG exit $? -> reports/val/gen_cfg_study_$TAG.json (report only)"
exit 0
