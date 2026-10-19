#!/usr/bin/env bash
# Gated day submit: waits until UTC date != $1, then submits each "slug|version|csv|message" line of $2 in order.
set -u
WAIT_DATE=$1; LIST=$2; C=enveda-CASMI26-molecule-id-mass-spectra
while [ "$(date -u +%Y%m%d)" = "$WAIT_DATE" ]; do sleep 300; done
sleep 120; echo "start $(date -u)"
n=0
while IFS='|' read -r K V F M; do
  [ -z "$K" ] && continue
  echo "== $K v$V"
  if ! .venv/Scripts/python scripts/submit_gate.py --file "$F" --message "$M" --submissions-today $n > /tmp/gate_$n.txt 2>&1 || ! grep -q "GATE PASS" /tmp/gate_$n.txt; then
    echo "gate FAIL"; cat /tmp/gate_$n.txt; continue; fi
  timeout 300 kaggle competitions submit -c $C -k "rafiurrahman01/$K" -v "$V" -f submission.csv -m "$M" 2>&1 | tail -2
  n=$((n+1))
done < "$LIST"
timeout 120 kaggle competitions submissions -c $C 2>&1 | sed -n 1,5p | cut -c1-120
