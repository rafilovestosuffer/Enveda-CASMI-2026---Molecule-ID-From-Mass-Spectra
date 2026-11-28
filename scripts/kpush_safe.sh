#!/usr/bin/env bash
# Kaggle push with a hard deadline (28 Nov 2026). On this laptop `timeout 600 kaggle kernels push` can hang far past
# 600 s: MSYS `timeout` signals the bash stub, not the native kaggle.exe, so a stuck upload blocked the p126g chain for
# 13 min until the process was killed by hand. This runs the push in the background, waits up to SECS, then kills the
# whole Windows process tree (taskkill /T /F on the stub's winpid) and reports 'push hung'.
#   bash kpush_safe.sh SECS <launcher...> kernels push -p DIR      e.g. kpush_safe.sh 600 bash scripts/kg_rhrh.sh kernels push -p DIR
# Prints the last non-'outdated' output line (or 'push hung after SECS s, killed'). Exit code: the launcher's, or 124.
set -u
SECS=$1; shift
tmp=$(mktemp)
PYTHONIOENCODING=utf-8 "$@" >"$tmp" 2>&1 &
p=$!
waited=0
while kill -0 "$p" 2>/dev/null && [ "$waited" -lt "$SECS" ]; do sleep 5; waited=$((waited + 5)); done
if kill -0 "$p" 2>/dev/null; then
  wp=$(cat "/proc/$p/winpid" 2>/dev/null)
  [ -n "$wp" ] && taskkill //F //T //PID "$wp" >/dev/null 2>&1
  for c in $(ps -ef 2>/dev/null | awk -v pp="$p" '$3 == pp {print $2}'); do
    cw=$(cat "/proc/$c/winpid" 2>/dev/null); [ -n "$cw" ] && taskkill //F //T //PID "$cw" >/dev/null 2>&1; kill -9 "$c" 2>/dev/null
  done
  kill -9 "$p" 2>/dev/null
  echo "push hung after $SECS s, killed"; rm -f "$tmp"; exit 124
fi
wait "$p"; rc=$?
if [ "${KS_ALL:-0}" = 1 ]; then grep -v -i outdated "$tmp"; else grep -v -i outdated "$tmp" | tail -1; fi   # KS_ALL=1: whole output
rm -f "$tmp"
exit $rc
