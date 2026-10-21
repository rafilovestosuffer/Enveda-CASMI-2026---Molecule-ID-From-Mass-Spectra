#!/usr/bin/env bash
# Wait for a Kaggle kernel to finish, then fetch its small outputs (log, json, txt, parquet; never .pt checkpoints).
# usage: bash scripts/dfp_wait.sh <owner/slug> <out_dir> [rhrh]   (third arg: use the team account CLI wrapper)
set -u
K="$1"; OUT="$2"; ACC="${3:-}"
KG="kaggle"; [ "$ACC" = "rhrh" ] && KG="bash scripts/kg_rhrh.sh"; [ "$ACC" = "k4" ] && KG="bash scripts/kg_k4.sh"
mkdir -p "$OUT"
while true; do
  S=$($KG kernels status "$K" 2>&1 | tail -1)
  case "$S" in
    *COMPLETE*|*ERROR*|*CANCEL*) echo "$(date -u +%H:%M:%S) $S"; break ;;
    *) sleep 90 ;;
  esac
done
$KG kernels output "$K" -p "$OUT" -o --file-pattern '.*\.(log|json|txt|parquet)$' 2>&1 | tail -3
ls -la "$OUT" "$OUT"/dfp_out 2>/dev/null | head -30
