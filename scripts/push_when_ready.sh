#!/usr/bin/env bash
# Push a kernel dir once every listed dependency kernel is COMPLETE; retry while the GPU session cap blocks it.
# usage: scripts/push_when_ready.sh KERNEL_DIR dep_owner/slug ...     (env KG=kaggle command, default kaggle)
set -u
cd "$(dirname "$0")/.." || exit 1
KG=${KG:-kaggle}; DIR=$1; shift
for dep in "$@"; do
  while true; do
    s=$($KG kernels status "$dep" 2>&1 | tail -1)
    case "$s" in *COMPLETE*) echo "$(date -u +%FT%TZ) dep ok $dep"; break ;;
      *ERROR*|*CANCEL*) echo "$(date -u +%FT%TZ) dep FAILED $dep: $s"; exit 3 ;; esac
    sleep 300
  done
done
for i in $(seq 1 72); do
  out=$($KG kernels push -p "$DIR" 2>&1 | tail -2)
  echo "$(date -u +%FT%TZ) push: $out"
  case "$out" in *successfully*) exit 0 ;; *"weekly GPU quota"*) echo "quota exhausted: not retrying"; exit 5 ;; esac
  sleep 600
done
exit 4
