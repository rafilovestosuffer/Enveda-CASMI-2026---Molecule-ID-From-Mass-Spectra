#!/usr/bin/env bash
# 1 Nov 2026 (D-2026-11-01-03): read-only watch for a new mechanism. Every 12 h: official CLI only (no HTML scrape).
# Writes reports/watch/<UTC>.txt with (a) public notebooks for this competition run since the last check,
# (b) the leaderboard top 25 and the gold line (rank 18), and logs one line to reports/post_reset_push.log.
# Flags NEW_TOP when the gold line (rank 18) rose by >= 0.010 since the last check. Never pushes, never submits.
set -u
cd /c/Users/Rafi/Desktop/ENVEDA-CASMI || exit 1
export PATH="/c/Users/Rafi/AppData/Local/hermes/hermes-agent/venv/Scripts:/usr/bin:$PATH" PYTHONUTF8=1
C=enveda-CASMI26-molecule-id-mass-spectra; W=reports/watch; mkdir -p $W; LOG=reports/post_reset_push.log
while true; do
  T=$(date -u +%Y%m%dT%H%M); F=$W/$T.txt; LAST=$(cat $W/last_check 2>/dev/null || echo 2026-10-31)
  { echo "# watch $T (since $LAST)"
    for p in 1 2 3; do kaggle kernels list --competition $C --sort-by dateRun --page-size 50 --page $p --csv 2>/dev/null; done \
      | grep -v -i "outdated\|^ref" | awk -F, -v d="$LAST" '$4 >= d' | sort -u
    echo "# leaderboard"
    kaggle competitions leaderboard -c $C -s 2>/dev/null | grep -E '^ *[0-9]+ ' | head -25
  } > $F
  NNB=$(awk '/^# leaderboard/{exit} !/^#/' $F | wc -l)
  GOLD=$(awk '/^# leaderboard/{f=1;next} f' $F | sed -n 18p | awk '{print $NF}')
  TOP=$(awk '/^# leaderboard/{f=1;next} f' $F | sed -n 1p | awk '{print $NF}')
  PREV=$(cat $W/last_gold 2>/dev/null || echo "$GOLD")
  FLAG=$(awk -v g="$GOLD" -v p="$PREV" 'BEGIN{print (g - p >= 0.010) ? "NEW_TOP" : "ok"}')
  echo "$(date -u +%FT%TZ) watch: $NNB new public notebooks since $LAST; top $TOP, gold line $GOLD (was $PREV) $FLAG -> $F" >> $LOG
  date -u +%F > $W/last_check; echo "$GOLD" > $W/last_gold
  sleep 43200
done
