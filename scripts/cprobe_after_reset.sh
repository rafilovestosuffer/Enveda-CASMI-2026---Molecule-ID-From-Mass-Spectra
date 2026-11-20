#!/usr/bin/env bash
# Rank-map probes of child-106 (D-2026-11-21-01, Rafi approved 21 Nov 2026): R1, R2, R3P pushed one at a time on account 1
# (rafiurrahman01) after the 21 Nov 00:00 UTC GPU reset (c218 holds the other GPU session), each fast commit checked and
# queued for scripts/daily_submit.sh (gate + official CLI). Restart-safe: lib_restart.sh push guard, queue de-dup.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
source scripts/lib_restart.sh
LOG=reports/post_reset_push.log
say() { echo "$(date -u +%FT%TZ) cprobe: $*" | tee -a "$LOG"; }
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH"
PY=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.venv/Scripts/python.exe
WT=/c/Users/Rafi/Desktop/ENVEDA-CASMI/.claude/worktrees/deep-research-better-score-02a488
W="kaggle"
Q=reports/submit_queue.txt
until [ "$(date -u +%Y%m%d%H%M)" -ge 202611210002 ]; do sleep 120; done
for V in r1 r2 r3p; do
  KD=$WT/EXP/EXP002/kernels/probe_${V}_c106
  K=rafiurrahman01/enveda-exp002-probe-${V}-c106
  [ -s "$KD/kernel-metadata.json" ] || { say "$V kernel dir missing"; exit 1; }
  if grep -q "^$K|" "$Q" 2>/dev/null || grep -q "SUBMITTED $K " reports/daily_submit.log 2>/dev/null; then
    say "$K already queued or submitted"; continue
  fi
  VER=""
  if needs_push_dir $W "$KD"; then
    ok=""
    for i in $(seq 1 48); do
      r=$(timeout 600 $W kernels push -p "$KD" 2>&1 | grep -v outdated | tail -1)
      case "$r" in *successfully*) VER=$(echo "$r" | grep -o -E 'version [0-9]+' | grep -o -E '[0-9]+' | head -1); say "$V pushed v$VER: $r"; ok=1; break ;; esac
      [ $((i % 4)) = 1 ] && say "$V push refused ($i): $r"
      sleep 900
    done
    [ -n "$ok" ] || { say "$V push failed after 12 h"; exit 2; }
  fi
  [ -n "$VER" ] || VER=1   # restart after a successful push: these probe kernels are new, first version is 1
  s=""
  for i in $(seq 1 240); do
    s=$(timeout 120 $W kernels status "$K" 2>&1 | tail -1)
    case "$s" in *COMPLETE*|*ERROR*|*CANCEL*) break ;; esac
    sleep 60
  done
  say "$K status: $s"
  case "$s" in *COMPLETE*) ;; *) say "$K not complete: NOT queued"; exit 3 ;; esac
  D=$WT/reports/val/probes_c106/$V; mkdir -p "$D"
  for try in 1 2 3; do
    PYTHONUTF8=1 PYTHONIOENCODING=utf-8 timeout 600 $W kernels output "$K" -p "$D" \
      --file-pattern '(^submission[.]csv$|^probe_audit[.]json$|^p5tail_audit[.]json$|[.]log$)' -o >/dev/null 2>&1
    [ -s "$D/submission.csv" ] && [ -s "$D/probe_audit.json" ] && break
    sleep 120
  done
  chk=$($PY - "$D" "$V" <<'EOF'
import json, sys, glob, pandas as pd
d, v = sys.argv[1], sys.argv[2]
bad = []
try:
    a = json.load(open(f'{d}/probe_audit.json'))
    if a.get('probe') != v: bad.append(f"probe {a.get('probe')}")
    s = pd.read_csv(f'{d}/submission.csv', dtype=str, keep_default_na=False)
    n = s['smiles'].str.split(';').map(len)
    if s.iloc[:, 0].nunique() != len(s) or len(s) < 1: bad.append(f'rows {len(s)}')
    if n.min() < 1 or n.max() > 25: bad.append(f'candidates {n.min()}..{n.max()}')
    logs = ''.join(open(f, encoding='utf-8', errors='replace').read() for f in glob.glob(f'{d}/*.log'))
    if logs and f'PROBE_{v.upper()}_APPLIED' not in logs: bad.append('marker missing in log')
except Exception as e:
    bad.append(repr(e)[:200])
print('OK ' + json.dumps(a) if not bad else 'BAD ' + '; '.join(bad))
EOF
)
  say "$K checks: $chk"
  case "$chk" in OK*) ;; *) say "$K NOT queued"; exit 4 ;; esac
  cp "$Q" "$Q.bak_$(date -u +%Y%m%dT%H%M)_cprobe" 2>/dev/null
  echo "$K|$VER|$D/submission.csv|$(cat "$KD/message.txt")" >> "$Q"
  say "queued $K v$VER"
done
say "all three probes queued"
