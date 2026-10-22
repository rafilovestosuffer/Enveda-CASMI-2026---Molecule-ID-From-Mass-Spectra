#!/usr/bin/env bash
# D-2026-10-22-01: after the weekly GPU quota reset (24 Oct 00:00 UTC), commit-smoke child-060a (gluzdov v18 verbatim)
# on Rafi's GPU and child-060b (v18, 6 generator parents) on the team GPU, check them, and put both queue lines right
# behind child-059b at the head of the queue (a first, b second). Never submits.
set -u
cd "$(dirname "$0")/.." || exit 1
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) c060: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:$PATH"
target=$(date -u -d "${C060_AT:-2026-10-24T00:02:00Z}" +%s)
while [ "$(date -u +%s)" -lt "$target" ]; do sleep 120; done
push() {  # owner dir
  for i in $(seq 1 30); do
    if [ "$1" = rhrhrhrhrh ]; then r=$(bash scripts/kg_rhrh.sh kernels push -p "$2" 2>&1 | tail -1)
    else r=$(kaggle kernels push -p "$2" 2>&1 | tail -1); fi
    case "$r" in *successfully*) say "pushed $2"; return 0 ;; esac
    say "push refused ($2): $r"; sleep 600
  done
  return 1
}
# c060a dropped 22 Oct (D-2026-10-22-10): it is gluzdov v18 = 0.456 public
push rhrhrhrhrh tmp/c060b_gluzdov_v18_rhrh
MK="RERUN False|PubChem ensemble rule|N1_CHALLENGER_FINAL|E004_PREFLIGHT"
ok=""
false && SMOKE_WAIT_MIN=180 bash scripts/smoke_check.sh rafiurrahman01 enveda-exp002-c060a-gluzdov-v18 enveda-exp002-c053-c027-pcl \
  "$MK|ANALOGUE_PARENTS active=20" \
  "exp002 child-060a = fork of dmitriigluzdov casmi-26-the-data-behind-spectra-to-structures latest (v18: v16 0.464 + 20 generator parents + five fold-safe FPNets); public calibration / new base, D-2026-10-22-01" \
  && ok="$ok a" || say "c060a smoke failed"
SMOKE_WAIT_MIN=180 bash scripts/smoke_check.sh rhrhrhrhrh enveda-exp002-c060b-gluzdov-v18 enveda-exp002-c053-c027-pcl \
  "$MK|ANALOGUE_PARENTS active=6" \
  "exp002 child-060b = gluzdov v18 fork with 6 generator parents = his v19 recipe (public 0.464); new base, D-2026-10-22-01/10" \
  && ok="$ok b" || say "c060b smoke failed"
Q=reports/submit_queue.txt
[ -n "$ok" ] || { say "no c060 variant passed"; exit 6; }
cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_c060"
lines=""
for v in $ok; do
  QL=reports/val/enveda-exp002-c060$v-gluzdov-v18/queue_line.txt
  [ -s "$QL" ] || continue
  ID=$(cut -d'|' -f1 "$QL"); grep -q "^$ID|" "$Q" && continue
  lines="$lines$(cat "$QL")"$'\n'
done
# insert right after a child-059b line if it is first, else at the head
{ if head -1 "$Q" | grep -q "c059-c053-c027-c3sr3"; then head -1 "$Q"; printf '%s' "$lines"; tail -n +2 "$Q";
  else printf '%s' "$lines"; cat "$Q"; fi; } > "$Q.tmp" && mv "$Q.tmp" "$Q"
say "queued c060:$ok"; cut -d'|' -f1 "$Q" | head -n 6 | tee -a "$LOG"
